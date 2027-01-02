#pragma once

#include "CoreMinimal.h"
#include "Traffic/TrafficSimulation.h"

enum class EWalkState : uint8
{
	Walking,
	Waiting,
	Crossing,
	Dodging
};

struct FPedestrian
{
	int32 Walk = INDEX_NONE;
	float Distance = 0.0f;
	/** +1 si recorre la acera en el orden de los puntos y −1 al revés. */
	float Heading = 1.0f;
	/** Separación de la línea y paso propios de cada persona. */
	float Side = 0.0f;
	float Pace = 130.0f;
	EWalkState State = EWalkState::Walking;
	int32 Crossing = INDEX_NONE;
	/** Extremo del paso por el que entra. */
	int32 End = 0;
	float CrossDistance = 0.0f;
	/** Último paso usado, para no dar la vuelta en él. */
	int32 LastCrossing = INDEX_NONE;
	float Waited = 0.0f;
	float DodgeLeft = 0.0f;
	FVector DodgeDirection = FVector::ZeroVector;
	FVector Location = FVector::ZeroVector;
	FVector Forward = FVector::ForwardVector;
	float Speed = 0.0f;
	int32 Serial = 0;

	bool IsActive() const { return Walk != INDEX_NONE; }
};

/** Sitio libre en un punto de la acera: cuánto hay que apartarse de la línea, o si no se pasa. */
struct FWalkClearance
{
	float Offset = 0.0f;
	bool bBlocked = false;
};

/** Dice si se puede ir en línea recta de un punto a otro. */
using FClearTest = TFunctionRef<bool(const FVector&, const FVector&)>;

/** Personas que pasean por las aceras, cruzan por los pasos y se apartan del jugador. */
class SEVILLADRIVE_API FPedestrianSimulation
{
public:
	void Start(const FTrafficNetwork& InNetwork, int32 Count, int32 Seed);

	/** Clearance[recorrido][punto]. Sin llamarla, todo está libre. */
	void SetClearance(TArray<TArray<FWalkClearance>>&& InClearance);

	void Step(float DeltaTime, const FTrafficSimulation& Traffic, TConstArrayView<FRoadObstacle> Obstacles, FClearTest IsClear);
	void Recycle(const FVector& Center, float Near, float Far, FSightTest IsSeen);
	void Scatter(const FVector& Center, float Radius);

	const TArray<FPedestrian>& GetPeople() const { return People; }
	/** Pasos con gente, para que los coches paren. */
	const TArray<FLaneHold>& GetHolds() const { return Holds; }
	/** Veces que alguien no se apartó a tiempo y hubo que sacarlo de debajo del coche. */
	int32 GetPushes() const { return Pushes; }
	int32 GetDodges() const { return Dodges; }
	int32 GetCrossed() const { return Crossed; }

private:
	bool TryPlace(FPedestrian& Person, const FVector& Center, float Near, float Far, FSightTest IsSeen);
	FVector Target(const FPedestrian& Person) const;
	const FWalkClearance& ClearanceAt(int32 Walk, float Distance) const;
	void Stroll(FPedestrian& Person, float DeltaTime);
	void Wait(FPedestrian& Person, float DeltaTime, const FTrafficSimulation& Traffic, TConstArrayView<FRoadObstacle> Obstacles);
	void Cross(FPedestrian& Person, float DeltaTime);
	bool MayCross(const FPedestrian& Person, const FTrafficSimulation& Traffic, TConstArrayView<FRoadObstacle> Obstacles) const;
	void Watch(FPedestrian& Person, const FRoadObstacle& Obstacle, FClearTest IsClear);
	void PushOut(FPedestrian& Person, const FRoadObstacle& Obstacle);
	void Move(FPedestrian& Person, const FVector& Goal, float MaxSpeed, float DeltaTime);
	void CollectHolds();

	const FTrafficNetwork* Network = nullptr;
	TArray<FPedestrian> People;
	TArray<TArray<FWalkClearance>> Clearance;
	TArray<FLaneHold> Holds;
	FRandomStream Random;
	int32 Pushes = 0;
	int32 Dodges = 0;
	int32 Crossed = 0;
};
