#include "Vehicle/SportsCarPawn.h"
#include "Vehicle/CarAudioComponent.h"
#include "SevillaDrive.h"
#include "Vehicle/SportsCarMovementComponent.h"
#include "Camera/CameraComponent.h"
#include "ChaosVehicleWheel.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Engine/LocalPlayer.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "InputActionValue.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"

namespace
{
	constexpr float CmsToKmh = 0.036f;
	constexpr float ResetHeightCm = 50.0f;
	constexpr float CameraRecenterSpeed = 1.5f;
	constexpr float AirAngularDamping = 1.5f;
	/** Ángulo de la pinza alrededor del eje, desde arriba: detrás del eje delantero y delante del trasero. */
	constexpr double CaliperAngle = 69.0;

	/** Las mallas de la rueda miran a +Y, el lado derecho; en el izquierdo se giran media vuelta. */
	FQuat GetWheelFacing(bool bLeft)
	{
		return FQuat(FRotator(0.0, bLeft ? 180.0 : 0.0, 0.0));
	}

	UStaticMeshComponent* AddVisualMesh(AActor& Owner, USceneComponent* Parent, FName Name)
	{
		UStaticMeshComponent* Component = Owner.CreateDefaultSubobject<UStaticMeshComponent>(Name);
		Component->SetupAttachment(Parent);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		return Component;
	}
}

ASportsCarPawn::ASportsCarPawn(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer.SetDefaultSubobjectClass<USportsCarMovementComponent>(VehicleMovementComponentName))
{
	CreateDefaultSubobject<UCarAudioComponent>(TEXT("Sonido"));
	PrimaryActorTick.bCanEverTick = true;

	GetMesh()->SetSimulatePhysics(true);
	GetMesh()->SetCollisionProfileName(TEXT("Vehicle"));
	GetMesh()->SetVisibility(false);

	BodyMesh = AddVisualMesh(*this, GetMesh(), TEXT("BodyMesh"));
	for (const TCHAR* Panel : { TEXT("Bonnet"), TEXT("Boot"), TEXT("DoorFL"), TEXT("DoorFR"), TEXT("DoorBL"), TEXT("DoorBR"), TEXT("Interior"), TEXT("Glass") })
	{
		PanelMeshes.Add(AddVisualMesh(*this, GetMesh(), *FString::Printf(TEXT("PanelMesh_%s"), Panel)));
	}
	for (const TCHAR* Corner : { TEXT("FL"), TEXT("FR"), TEXT("BL"), TEXT("BR") })
	{
		AddWheel(Corner);
	}

	ChaseArm = CreateDefaultSubobject<USpringArmComponent>(TEXT("ChaseArm"));
	ChaseArm->SetupAttachment(GetMesh());
	ChaseArm->SetRelativeLocation(FVector(0.0, 0.0, 104.0));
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
	BonnetCamera->SetRelativeLocation(FVector(95.0, 0.0, 122.0));
	BonnetCamera->SetFieldOfView(85.0f);
	BonnetCamera->bAutoActivate = false;

	SportsCarMovement = CastChecked<USportsCarMovementComponent>(GetVehicleMovementComponent());
}

void ASportsCarPawn::AddWheel(const TCHAR* Corner)
{
	const bool bFront = Corner[0] == TEXT('F');
	const bool bLeft = Corner[1] == TEXT('L');
	USceneComponent* Hub = CreateDefaultSubobject<USceneComponent>(*FString::Printf(TEXT("WheelHub_%s"), Corner));
	Hub->SetupAttachment(GetMesh(), *FString::Printf(TEXT("Phys_Wheel_%s"), Corner));
	WheelHubs.Add(Hub);

	WheelMeshes.Add(AddVisualMesh(*this, Hub, *FString::Printf(TEXT("WheelMesh_%s"), Corner)));
	WheelMeshes.Last()->SetRelativeRotation(GetWheelFacing(bLeft));

	CaliperMeshes.Add(AddVisualMesh(*this, Hub, *FString::Printf(TEXT("CaliperMesh_%s"), Corner)));
	CaliperMeshes.Last()->SetRelativeRotation(FQuat(FRotator(bFront ? CaliperAngle : -CaliperAngle, 0.0, 0.0)) * GetWheelFacing(bLeft));
}

void ASportsCarPawn::AddLocalParts()
{
	if (FParse::Param(FCommandLine::Get(), TEXT("NoLocalParts")))
	{
		return;
	}
	const auto Attach = [this](const TCHAR* Path, USceneComponent* Parent)
	{
		UStaticMesh* Part = FPackageName::DoesPackageExist(Path) ? LoadObject<UStaticMesh>(nullptr, Path) : nullptr;
		if (!Part)
		{
			return;
		}
		UStaticMeshComponent* Component = NewObject<UStaticMeshComponent>(this);
		Component->SetStaticMesh(Part);
		Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Component->SetupAttachment(Parent);
		Component->RegisterComponent();
	};
	Attach(TEXT("/Game/Cars/Local/SM_Car_LocalBody"), BodyMesh);
	for (UStaticMeshComponent* Wheel : WheelMeshes)
	{
		Attach(TEXT("/Game/Cars/Local/SM_Car_LocalWheel"), Wheel);
	}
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

	AddLocalParts();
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
	UpdateWheels();
	UpdateChaseCamera(DeltaTime);
}

void ASportsCarPawn::UpdateWheels()
{
	const int32 NumWheels = FMath::Min(WheelHubs.Num(), SportsCarMovement->Wheels.Num());
	for (int32 Index = 0; Index < NumWheels; ++Index)
	{
		const UChaosVehicleWheel* Wheel = SportsCarMovement->Wheels[Index];
		WheelHubs[Index]->SetRelativeLocationAndRotation(FVector(0.0, 0.0, Wheel->GetSuspensionOffset()), FRotator(0.0, Wheel->GetSteerAngle(), 0.0));
		const bool bLeft = Index % 2 == 0;
		WheelMeshes[Index]->SetRelativeRotation(FQuat(FRotator(Wheel->GetRotationAngle(), 0.0, 0.0)) * GetWheelFacing(bLeft));
	}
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
