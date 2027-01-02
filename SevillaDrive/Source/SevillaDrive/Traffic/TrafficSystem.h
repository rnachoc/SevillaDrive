#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "Traffic/TrafficNetwork.h"
#include "Traffic/TrafficSimulation.h"
#include "TrafficSystem.generated.h"

class UBoxComponent;
class UCityAudioComponent;
class UCrowdComponent;
class UInstancedStaticMeshComponent;
class UStaticMesh;

/** Un tipo de vehículo de tráfico. Medidas en centímetros. */
USTRUCT()
struct FTrafficModel
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<UStaticMesh> Body;

	UPROPERTY()
	TObjectPtr<UStaticMesh> Wheel;

	UPROPERTY()
	float Length = 430.0f;

	UPROPERTY()
	float FrontOverhang = 85.0f;

	UPROPERTY()
	float WheelBase = 260.0f;

	UPROPERTY()
	float Width = 180.0f;

	UPROPERTY()
	float Height = 145.0f;

	UPROPERTY()
	float WheelRadius = 32.0f;

	UPROPERTY()
	float WheelScale = 1.0f;

	UPROPERTY()
	float Weight = 1.0f;

	UPROPERTY()
	bool bLarge = false;

	UPROPERTY()
	bool bWhite = false;
};

/** Caja que acompaña a un coche cercano para que el del jugador choque con él. */
USTRUCT()
struct FTrafficBlocker
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<UBoxComponent> Box;

	int32 Car = INDEX_NONE;
	int32 Serial = 0;
};

/** Coche golpeado: deja de circular y pasa a moverlo la física. */
USTRUCT()
struct FTrafficWreck
{
	GENERATED_BODY()

	UPROPERTY()
	TObjectPtr<UBoxComponent> Box;

	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> Body;

	UPROPERTY()
	TObjectPtr<UInstancedStaticMeshComponent> Wheels;

	int32 Model = 0;
	float Age = 0.0f;
	bool bActive = false;
};

/** Tráfico y semáforos del mapa: mueve la simulación y dibuja sus coches. Lo rellena build_sevilla.py. */
UCLASS()
class SEVILLADRIVE_API ATrafficSystem : public AActor
{
	GENERATED_BODY()

public:
	ATrafficSystem();

	virtual void BeginPlay() override;
	virtual void Tick(float DeltaTime) override;

	const FTrafficSimulation& GetSimulation() const { return Simulation; }
	int32 GetWrecks() const { return Wrecked; }
	UCrowdComponent* GetCrowd() const { return Crowd; }

	UPROPERTY()
	FTrafficNetwork Network;

	UPROPERTY()
	TArray<FTrafficModel> Models;

	/** Lentes roja, ámbar y verde: discos de un metro de radio. */
	UPROPERTY()
	TArray<TObjectPtr<UStaticMesh>> LensMeshes;

	UPROPERTY(VisibleAnywhere, Category = "Sonido")
	TObjectPtr<UCityAudioComponent> Audio;

	UPROPERTY(VisibleAnywhere, Category = "Peatones")
	TObjectPtr<UCrowdComponent> Crowd;

	UPROPERTY(EditAnywhere, Category = "Tráfico")
	int32 CarCount = 56;

private:
	/** Apoya carriles y aceras en el suelo del mapa. */
	void SnapToGround();
	void CreateCarMeshes();
	void CreateSignals();
	void CreateBlockers();
	void CreateWrecks();

	void GatherObstacles(const APawn* Player);
	void StepSimulation(float DeltaTime);
	bool IsSeen(const FVector& Spot) const;
	/** Posición de un coche: el punto del suelo entre sus dos ejes. */
	FTransform CarPose(const FTrafficCar& Car) const;
	void UpdateCars(float DeltaTime);
	void PaintCar(int32 CarIndex, UInstancedStaticMeshComponent* Body, int32 Instance) const;
	void UpdateBlockers(const APawn* Player);
	void CheckImpacts(const APawn* Player);
	void Wreck(int32 CarIndex, const FTransform& Pose);
	void UpdateWrecks(const APawn* Player, float DeltaTime);
	void UpdateSignals();
	/** Motores de los coches cercanos y cláxones de los que esperan detrás del jugador. */
	void UpdateSound(const APawn* Player);
	void Report();

	FTrafficSimulation Simulation;
	TArray<FRoadObstacle> Obstacles;
	TArray<FLaneHold> Holds;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Bodies;

	/** Las ruedas de cada tipo, cuatro por coche. */
	UPROPERTY(Transient)
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Wheels;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Lenses;

	UPROPERTY(Transient)
	TArray<FTrafficBlocker> Blockers;

	UPROPERTY(Transient)
	TArray<FTrafficWreck> Wreckage;

	/** Sitio de cada coche entre las instancias de su tipo. */
	TArray<int32> Slots;
	TArray<int32> PaintedSerial;
	TArray<float> Spin;
	TArray<int32> LensSlots;
	TArray<bool> LensLit;
	double NextHorn = 0.0;
	double NextReport = 60.0;
	int32 Wrecked = 0;
};
