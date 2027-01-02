#include "Vehicle/CarAudioComponent.h"
#include "ChaosWheeledVehicleMovementComponent.h"
#include "Components/AudioComponent.h"
#include "Sound/SoundBase.h"
#include "WheeledVehiclePawn.h"

namespace
{
	constexpr float CmsToKmhAudio = 0.036f;
}

float CarAudio::EngineGain(float Rpm, TConstArrayView<float> LoopRpm, int32 Index)
{
	if (!LoopRpm.IsValidIndex(Index))
	{
		return 0.0f;
	}
	const float Own = LoopRpm[Index];
	const bool bBelow = Rpm < Own;
	const int32 Other = bBelow ? Index - 1 : Index + 1;
	if (!LoopRpm.IsValidIndex(Other))
	{
		return 1.0f;
	}
	const float Share = FMath::Clamp((Rpm - Own) / (LoopRpm[Other] - Own), 0.0f, 1.0f);
	// Potencia constante: los dos bucles no están en fase.
	return FMath::Cos(Share * UE_HALF_PI);
}

UCarAudioComponent::UCarAudioComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UCarAudioComponent::BeginPlay()
{
	Super::BeginPlay();
	for (const TSoftObjectPtr<USoundBase>& Sound : EngineSounds)
	{
		Engine.Add(MakeLoop(Sound));
	}
	Roll = MakeLoop(RollSound);
	Skid = MakeLoop(SkidSound);
	Wind = MakeLoop(WindSound);
}

UAudioComponent* UCarAudioComponent::MakeLoop(const TSoftObjectPtr<USoundBase>& Sound)
{
	UAudioComponent* Result = NewObject<UAudioComponent>(GetOwner());
	Result->SetupAttachment(GetOwner()->GetRootComponent());
	Result->bAutoActivate = false;
	Result->bAllowSpatialization = false;
	Result->SetSound(Sound.LoadSynchronous());
	Result->SetVolumeMultiplier(UE_KINDA_SMALL_NUMBER);
	Result->RegisterComponent();
	Result->Play();
	return Result;
}

void UCarAudioComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const AWheeledVehiclePawn* Car = Cast<AWheeledVehiclePawn>(GetOwner());
	UChaosWheeledVehicleMovementComponent* Movement = Car ? Cast<UChaosWheeledVehicleMovementComponent>(Car->GetVehicleMovementComponent()) : nullptr;
	if (!Movement || Engine.Num() != EngineRpm.Num() || !Roll)
	{
		return;
	}
	const float Rpm = Movement->GetEngineRotationSpeed();
	const float Speed = FMath::Abs(Movement->GetForwardSpeed()) * CmsToKmhAudio;
	LoadLevel = FMath::FInterpTo(LoadLevel, FMath::Abs(Movement->GetThrottleInput()), DeltaTime, 8.0f);
	for (int32 Index = 0; Index < Engine.Num(); ++Index)
	{
		Engine[Index]->SetVolumeMultiplier(FMath::Max(CarAudio::EngineGain(Rpm, EngineRpm, Index) * (0.35f + 0.45f * LoadLevel), UE_KINDA_SMALL_NUMBER));
		Engine[Index]->SetPitchMultiplier(FMath::Clamp(Rpm / EngineRpm[Index], 0.5f, 2.0f));
	}
	float Slip = 0.0f;
	int32 Grounded = 0;
	for (int32 Wheel = 0; Wheel < Movement->GetNumWheels(); ++Wheel)
	{
		const FWheelStatus& State = Movement->GetWheelState(Wheel);
		Grounded += State.bInContact ? 1 : 0;
		if (State.bInContact && (State.bIsSlipping || State.bIsSkidding))
		{
			Slip = 1.0f;
		}
	}
	SkidLevel = FMath::FInterpTo(SkidLevel, Speed > 8.0f ? Slip : 0.0f, DeltaTime, 10.0f);
	const float Rolling = Grounded > 0 ? FMath::Clamp(Speed / 100.0f, 0.0f, 1.0f) : 0.0f;
	Roll->SetVolumeMultiplier(FMath::Max(0.5f * Rolling, UE_KINDA_SMALL_NUMBER));
	Roll->SetPitchMultiplier(0.8f + Speed / 300.0f);
	Skid->SetVolumeMultiplier(FMath::Max(0.45f * SkidLevel, UE_KINDA_SMALL_NUMBER));
	Wind->SetVolumeMultiplier(FMath::Max(0.6f * FMath::Square(FMath::Clamp(Speed / 220.0f, 0.0f, 1.0f)), UE_KINDA_SMALL_NUMBER));
}
