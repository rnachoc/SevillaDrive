#include "Vehicle/SportsCarPawn.h"
#include "SevillaDrive.h"
#include "Vehicle/SportsCarMovementComponent.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputActionValue.h"

namespace
{
	constexpr float CmsToKmh = 0.036f;
	constexpr float ResetHeightCm = 50.0f;
	constexpr float CameraRecenterSpeed = 1.5f;
	constexpr float AirAngularDamping = 1.5f;

	UStaticMeshComponent* AddVisualMesh(AActor& Owner, USceneComponent* Parent, FName Name, FName Socket)
	{
		UStaticMeshComponent* Component = Owner.CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Component->SetupAttachment(Parent, Socket);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		return Component;
	}
}

ASportsCarPawn::ASportsCarPawn(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<USportsCarMovementComponent>(VehicleMovementComponentName))
{
	PrimaryActorTick.bCanEverTick = true;

	GetMesh()->SetSimulatePhysics(true);
	GetMesh()->SetCollisionProfileName(TEXT("Vehicle"));

	BodyMesh = AddVisualMesh(*this, GetMesh(), TEXT("BodyMesh"), NAME_None);
	GlassMesh = AddVisualMesh(*this, GetMesh(), TEXT("GlassMesh"), NAME_None);
	for (const TCHAR* Corner : { TEXT("FL"), TEXT("FR"), TEXT("BL"), TEXT("BR") })
	{
		WheelMeshes.Add(AddVisualMesh(*this, GetMesh(), *FString::Printf(TEXT("WheelMesh_%s"), Corner), *FString::Printf(TEXT("Phys_Wheel_%s"), Corner)));
		// El eje de la malla es su Y y su cara exterior mira a +Y: se gira hacia el eje del hueso y se refleja en la izquierda.
		const bool bLeft = Corner[1] == TEXT('L');
		WheelMeshes.Last()->SetRelativeRotation(FRotator(0.0, bLeft ? -90.0 : 90.0, 0.0));
		WheelMeshes.Last()->SetRelativeScale3D(FVector(bLeft ? -1.0 : 1.0, 1.0, 1.0));
	}

	ChaseArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("ChaseArm"));
	ChaseArm->SetupAttachment(GetMesh());
	ChaseArm->SetRelativeLocation(FVector(0.0, 0.0, 90.0));
	ChaseArm->TargetArmLength = 520.0f;
	ChaseArm->SocketOffset = FVector(0.0, 0.0, 90.0);
	ChaseArm->bInheritPitch = false;
	ChaseArm->bInheritRoll = false;
	ChaseArm->bDoCollisionTest = false;
	ChaseArm->bEnableCameraRotationLag = true;
	ChaseArm->CameraRotationLagSpeed = 6.0f;

	ChaseCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("ChaseCamera"));
	ChaseCamera->SetupAttachment(ChaseArm);
	ChaseCamera->SetRelativeRotation(FRotator(-6.0, 0.0, 0.0));

	BonnetCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("BonnetCamera"));
	BonnetCamera->SetupAttachment(GetMesh());
	BonnetCamera->SetRelativeLocation(FVector(70.0, 0.0, 115.0));
	BonnetCamera->SetFieldOfView(85.0f);
	BonnetCamera->bAutoActivate = false;

	SportsCarMovement = CastChecked<USportsCarMovementComponent>(GetVehicleMovementComponent());
}

void ASportsCarPawn::PawnClientRestart()
{
	Super::PawnClientRestart();

	const APlayerController* PlayerController = Cast<APlayerController>(GetController());
	const ULocalPlayer* LocalPlayer = PlayerController ? PlayerController->GetLocalPlayer() : nullptr;
	UEnhancedInputLocalPlayerSubsystem* Subsystem = ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(LocalPlayer);
	if (!Subsystem)
	{
		return;
	}
	for (int32 Index = 0; Index < InputContexts.Num(); ++Index)
	{
		if (InputContexts[Index])
		{
			// Los últimos de la lista mandan sobre los primeros.
			Subsystem->AddMappingContext(InputContexts[Index], Index);
		}
	}
}

void ASportsCarPawn::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);

	UEnhancedInputComponent* Input = Cast<UEnhancedInputComponent>(PlayerInputComponent);
	if (!Input)
	{
		UE_LOG(LogSevillaDrive, Error, TEXT("%s necesita Enhanced Input."), *GetName());
		return;
	}

	for (const ETriggerEvent Event : { ETriggerEvent::Triggered, ETriggerEvent::Completed })
	{
		Input->BindAction(SteeringAction, Event, this, &ASportsCarPawn::OnSteering);
		Input->BindAction(ThrottleAction, Event, this, &ASportsCarPawn::OnThrottle);
		Input->BindAction(BrakeAction, Event, this, &ASportsCarPawn::OnBrake);
	}
	Input->BindAction(HandbrakeAction, ETriggerEvent::Started, this, &ASportsCarPawn::OnHandbrakePressed);
	Input->BindAction(HandbrakeAction, ETriggerEvent::Completed, this, &ASportsCarPawn::OnHandbrakeReleased);
	Input->BindAction(LookAroundAction, ETriggerEvent::Triggered, this, &ASportsCarPawn::OnLookAround);
	Input->BindAction(ToggleCameraAction, ETriggerEvent::Started, this, &ASportsCarPawn::ToggleCamera);
	Input->BindAction(ResetAction, ETriggerEvent::Started, this, &ASportsCarPawn::OnReset);
	Input->BindAction(ShiftUpAction, ETriggerEvent::Started, this, &ASportsCarPawn::OnShiftUp);
	Input->BindAction(ShiftDownAction, ETriggerEvent::Started, this, &ASportsCarPawn::OnShiftDown);
	Input->BindAction(ToggleGearboxAction, ETriggerEvent::Started, this, &ASportsCarPawn::OnToggleGearbox);
	Input->BindAction(ToggleTractionAction, ETriggerEvent::Started, this, &ASportsCarPawn::OnToggleTraction);
}

void ASportsCarPawn::BeginPlay()
{
	Super::BeginPlay();

	StartTransform = GetActorTransform();
}

void ASportsCarPawn::FellOutOfWorld(const UDamageType& DamageType)
{
	PlaceAt(StartTransform);
}

void ASportsCarPawn::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);

	GetMesh()->SetAngularDamping(SportsCarMovement->IsMovingOnGround() ? 0.0f : AirAngularDamping);
	UpdateChaseCamera(DeltaTime);
}

void ASportsCarPawn::UpdateChaseCamera(float DeltaTime)
{
	const float Yaw = FMath::FInterpTo(static_cast<float>(ChaseArm->GetRelativeRotation().Yaw), 0.0f, DeltaTime, CameraRecenterSpeed);
	ChaseArm->SetRelativeRotation(FRotator(0.0, Yaw, 0.0));

	const float SpeedKmh = FMath::Abs(SportsCarMovement->GetForwardSpeed()) * CmsToKmh;
	ChaseCamera->SetFieldOfView(static_cast<float>(FMath::GetMappedRangeValueClamped(FVector2D(0.0, FullFieldOfViewSpeed), ChaseFieldOfView, static_cast<double>(SpeedKmh))));
}

void ASportsCarPawn::SetSteering(float Value)
{
	SportsCarMovement->SetSteeringInput(Value);
}

void ASportsCarPawn::SetThrottle(float Value)
{
	SportsCarMovement->SetThrottleInput(Value);
}

void ASportsCarPawn::SetBrake(float Value)
{
	SportsCarMovement->SetBrakeInput(Value);
}

void ASportsCarPawn::SetHandbrake(bool bEnabled)
{
	SportsCarMovement->SetHandbrakeInput(bEnabled);
}

void ASportsCarPawn::PlaceAt(const FTransform& Transform)
{
	SetActorTransform(Transform, false, nullptr, ETeleportType::TeleportPhysics);
	GetMesh()->SetPhysicsLinearVelocity(FVector::ZeroVector);
	GetMesh()->SetPhysicsAngularVelocityInDegrees(FVector::ZeroVector);
	SportsCarMovement->ResetVehicle();
}

void ASportsCarPawn::ToggleCamera()
{
	const bool bUseBonnet = ChaseCamera->IsActive();
	ChaseCamera->SetActive(!bUseBonnet);
	BonnetCamera->SetActive(bUseBonnet);
}

void ASportsCarPawn::OnSteering(const FInputActionValue& Value)
{
	SetSteering(Value.Get<float>());
}

void ASportsCarPawn::OnThrottle(const FInputActionValue& Value)
{
	SetThrottle(Value.Get<float>());
}

void ASportsCarPawn::OnBrake(const FInputActionValue& Value)
{
	SetBrake(Value.Get<float>());
}

void ASportsCarPawn::OnHandbrakePressed()
{
	SetHandbrake(true);
}

void ASportsCarPawn::OnHandbrakeReleased()
{
	SetHandbrake(false);
}

void ASportsCarPawn::OnLookAround(const FInputActionValue& Value)
{
	ChaseArm->AddLocalRotation(FRotator(0.0, Value.Get<float>(), 0.0));
}

void ASportsCarPawn::OnReset()
{
	PlaceAt(FTransform(FRotator(0.0, GetActorRotation().Yaw, 0.0), GetActorLocation() + FVector(0.0, 0.0, ResetHeightCm)));
}

void ASportsCarPawn::OnShiftUp()
{
	SportsCarMovement->ShiftUp();
}

void ASportsCarPawn::OnShiftDown()
{
	SportsCarMovement->ShiftDown();
}

void ASportsCarPawn::OnToggleGearbox()
{
	SportsCarMovement->ToggleAutomaticGearbox();
}

void ASportsCarPawn::OnToggleTraction()
{
	SportsCarMovement->SetTractionControl(!SportsCarMovement->IsTractionControlOn());
}
