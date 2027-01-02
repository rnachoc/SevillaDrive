#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Traffic/PedestrianSimulation.h"
#include "CrowdComponent.generated.h"

class UAnimSequence;
class USkeletalMesh;
class USkeletalMeshComponent;

/** Una persona distinta: su malla, sus animaciones y los cm/s a los que avanza cada una. */
USTRUCT()
struct FPersonModel
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<USkeletalMesh> Mesh;

	UPROPERTY()
	TObjectPtr<UAnimSequence> Walk;

	UPROPERTY()
	TObjectPtr<UAnimSequence> Run;

	UPROPERTY()
	TObjectPtr<UAnimSequence> Idle;

	UPROPERTY()
	float WalkSpeed = 105.0f;

	UPROPERTY()
	float RunSpeed = 200.0f;
};

/** Los peatones del mapa. Lo mueve ATrafficSystem, que es quien tiene los coches y los semáforos. */
UCLASS()
class SEVILLADRIVE_API UCrowdComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	/** Mide el sitio libre de las aceras y coloca a la gente alrededor de `Center`. */
	void Start(const FTrafficNetwork& Network, const FVector& Center);
	void Step(float DeltaTime, const FTrafficSimulation& Traffic, TConstArrayView<FRoadObstacle> Obstacles, const FVector& Center, FSightTest IsSeen);

	const FPedestrianSimulation& GetSimulation() const { return Simulation; }
	/** Pasos con gente, para que los coches paren. */
	TConstArrayView<FLaneHold> GetHolds() const { return Simulation.GetHolds(); }

	UPROPERTY()
	TArray<FPersonModel> Models;

	UPROPERTY(EditAnywhere, Category = "Peatones")
	int32 PeopleCount = 40;

private:
	TArray<TArray<FWalkClearance>> MeasureClearance(const FTrafficNetwork& Network) const;
	void CreateBodies();
	void Pose(int32 Index);

	FPedestrianSimulation Simulation;
	/** Ignora coches, jugador y el propio tráfico: solo el mobiliario y los edificios cortan el paso. */
	FCollisionQueryParams Query;

	UPROPERTY(Transient)
	TArray<TObjectPtr<USkeletalMeshComponent>> Bodies;

	/** Animación que lleva puesta cada persona. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UAnimSequence>> Playing;
};
