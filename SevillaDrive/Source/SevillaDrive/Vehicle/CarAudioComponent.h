#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "CarAudioComponent.generated.h"

class UAudioComponent;
class USoundBase;

namespace CarAudio
{
	/** Volumen del bucle `Index` a `Rpm`: solo suenan los dos que rodean al régimen, sin bajón al pasar de uno a otro. */
	SEVILLADRIVE_API float EngineGain(float Rpm, TConstArrayView<float> LoopRpm, int32 Index);
}

/** Sonido del coche del jugador: motor, rodadura, derrape y viento. Los sonidos se enlazan en DefaultGame.ini. */
UCLASS(Config = Game)
class SEVILLADRIVE_API UCarAudioComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UCarAudioComponent();

	virtual void BeginPlay() override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	UAudioComponent* MakeLoop(const TSoftObjectPtr<USoundBase>& Sound);

	/** Un bucle por cada régimen de EngineRpm. */
	UPROPERTY(Config)
	TArray<TSoftObjectPtr<USoundBase>> EngineSounds;

	UPROPERTY(Config)
	TArray<float> EngineRpm;

	UPROPERTY(Config)
	TSoftObjectPtr<USoundBase> RollSound;

	UPROPERTY(Config)
	TSoftObjectPtr<USoundBase> SkidSound;

	UPROPERTY(Config)
	TSoftObjectPtr<USoundBase> WindSound;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UAudioComponent>> Engine;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Roll;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Skid;

	UPROPERTY(Transient)
	TObjectPtr<UAudioComponent> Wind;

	float SkidLevel = 0.0f;
	float LoadLevel = 0.0f;
};
