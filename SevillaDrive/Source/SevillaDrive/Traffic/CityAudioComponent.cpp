#include "Traffic/CityAudioComponent.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"
#include "Sound/SoundBase.h"

void UCityAudioComponent::Start()
{
	Near = NewObject<USoundAttenuation>(this);
	Near->Attenuation.AttenuationShapeExtents = FVector(400.0);
	Near->Attenuation.FalloffDistance = 3500.0f;
	if (Background)
	{
		UGameplayStatics::SpawnSound2D(this, Background, 0.5f);
	}
	for (int32 Voice = 0; Motor && Voice < Voices; ++Voice)
	{
		UAudioComponent* Sound = NewObject<UAudioComponent>(GetOwner());
		Sound->SetupAttachment(GetOwner()->GetRootComponent());
		Sound->bAutoActivate = false;
		Sound->AttenuationSettings = Near;
		Sound->SetSound(Motor);
		Sound->SetVolumeMultiplier(UE_KINDA_SMALL_NUMBER);
		Sound->RegisterComponent();
		Sound->Play();
		Motors.Add(Sound);
	}
}

void UCityAudioComponent::Update(TConstArrayView<FHeardCar> Cars)
{
	for (int32 Voice = 0; Voice < Motors.Num(); ++Voice)
	{
		if (!Cars.IsValidIndex(Voice))
		{
			Motors[Voice]->SetVolumeMultiplier(UE_KINDA_SMALL_NUMBER);
			continue;
		}
		const float Speed = Cars[Voice].Speed;
		Motors[Voice]->SetWorldLocation(Cars[Voice].Location);
		Motors[Voice]->SetPitchMultiplier(0.75f + FMath::Clamp(Speed / 1800.0f, 0.0f, 0.8f));
		Motors[Voice]->SetVolumeMultiplier(0.25f + 0.45f * FMath::Clamp(Speed / 1400.0f, 0.0f, 1.0f));
	}
}

void UCityAudioComponent::Honk(const FVector& Location)
{
	if (Horn)
	{
		UGameplayStatics::PlaySoundAtLocation(this, Horn, Location, 1.0f, 1.0f, 0.0f, Near);
	}
}
