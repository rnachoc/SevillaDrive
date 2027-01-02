#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "CityAudioComponent.generated.h"

class UAudioComponent;
class USoundAttenuation;
class USoundBase;

/** Un coche que se oye: dónde va y a qué velocidad. */
struct FHeardCar
{
	FVector Location;
	float Speed = 0.0f;
};

/** Sonido de la ciudad: fondo, motores de los coches cercanos y cláxones. Lo mueve ATrafficSystem. */
UCLASS()
class SEVILLADRIVE_API UCityAudioComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	void Start();
	/** Cars: los más cercanos al jugador, como mucho tantos como voces haya. */
	void Update(TConstArrayView<FHeardCar> Cars);
	void Honk(const FVector& Location);

	static constexpr int32 Voices = 6;

	UPROPERTY()
	TObjectPtr<USoundBase> Background;

	UPROPERTY()
	TObjectPtr<USoundBase> Motor;

	UPROPERTY()
	TObjectPtr<USoundBase> Horn;

private:
	UPROPERTY(Transient)
	TArray<TObjectPtr<UAudioComponent>> Motors;

	UPROPERTY(Transient)
	TObjectPtr<USoundAttenuation> Near;
};
