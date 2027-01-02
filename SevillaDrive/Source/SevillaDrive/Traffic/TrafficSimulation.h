#pragma once

#include "CoreMinimal.h"
#include "Traffic/TrafficNetwork.h"

/** Algo que ocupa sitio y no circula por los carriles: el coche del jugador o uno accidentado. */
struct FRoadObstacle
{
	FVector Location = FVector::ZeroVector;
	FVector Forward = FVector::ForwardVector;
	FVector Velocity = FVector::ZeroVector;
	float HalfLength = 240.0f;
	float HalfWidth = 95.0f;
	bool bPlayer = false;
};

/** Paso de peatones por el que hay gente cruzando o esperando. */
struct FLaneHold
{
	FLanePoint Point;
	/** Ya hay alguien delante: se frena como sea. */
	bool bOccupied = false;
};

struct FTrafficCarType
{
	float Length = 430.0f;
	/** Del parachoques delantero al eje delantero, y distancia entre ejes. */
	float FrontOverhang = 85.0f;
	float WheelBase = 260.0f;
	float Weight = 1.0f;
	/** Los largos no se meten por calles de un carril. */
	bool bLarge = false;
};

struct FTrafficCar
{
	int32 Lane = INDEX_NONE;
	int32 Next = INDEX_NONE;
	int32 Previous = INDEX_NONE;
	/** Carriles anteriores que aún pisa, para colocar el eje trasero. */
	int32 BeforePrevious = INDEX_NONE;
	/** Posición del parachoques delantero. */
	float Distance = 0.0f;
	float Speed = 0.0f;
	float Acceleration = 0.0f;
	float Waited = 0.0f;
	/** Tiempo parado por culpa del jugador o de un accidente. */
	float Blocked = 0.0f;
	/** Giro reservado al que todavía no ha entrado o que está recorriendo. */
	int32 Reserved = INDEX_NONE;
	/** Lleva mucho esperando y a la salida del cruce hay sitio: los demás le dejan pasar. */
	bool bStarving = false;
	int32 Type = 0;
	/** Cambia cada vez que el hueco se reutiliza para otro coche. */
	int32 Serial = 0;

	bool IsActive() const { return Lane != INDEX_NONE; }
};

/** Dice si un sitio está a la vista del jugador. */
using FSightTest = TFunctionRef<bool(const FVector&)>;

/** Coches que recorren la red, respetan semáforos, ceden en los cruces y se paran ante obstáculos. */
class SEVILLADRIVE_API FTrafficSimulation
{
public:
	void Start(const FTrafficNetwork& InNetwork, TConstArrayView<FTrafficCarType> InTypes, int32 Count, int32 Seed);

	/** Reparte los coches por la red sin mirar si se ven. */
	void Scatter(const FVector& Center, float Radius);

	void Step(float DeltaTime, TConstArrayView<FRoadObstacle> Obstacles, TConstArrayView<FLaneHold> Holds);

	/** Lleva los coches que sobran lejos a los alrededores del jugador, siempre donde no se vean aparecer. */
	void Recycle(const FVector& Center, float Near, float Far, FSightTest IsSeen);

	void Remove(int32 Index);

	const TArray<FTrafficCar>& GetCars() const { return Cars; }
	double GetTime() const { return Time; }

	/** Punto de la trayectoria de un coche a `Back` centímetros de su parachoques delantero. */
	FVector PointBehind(const FTrafficCar& Car, float Back) const;

	/** Hueco hasta el primer coche que llega a un punto de un carril y su velocidad. */
	bool FindApproaching(const FLanePoint& Point, float Reach, float& OutGap, float& OutSpeed) const;

	/** Más tiempo que un coche ha pasado quieto sin que lo bloquee un obstáculo. */
	float GetLongestWait() const { return LongestWait; }
	int32 GetRedLightsRun() const { return RedLightsRun; }
	int32 GetFinished() const { return Finished; }
	/** Veces que dos coches de la simulación se han solapado en el mismo carril. */
	int32 GetOverlaps() const { return Overlaps; }

private:
	struct FAhead
	{
		float Gap = TNumericLimits<float>::Max();
		float Speed = 0.0f;
	};

	void Index();
	void Enter(FTrafficCar& Car, int32 Lane, float Distance);
	bool TryPlace(FTrafficCar& Car, const FVector& Center, float Near, float Far, FSightTest IsSeen);
	bool HasRoom(int32 Lane, float Distance, float Length) const;
	int32 ChooseNext(const FTrafficCar& Car, int32 Lane);
	float Plan(int32 CarIndex, TConstArrayView<FRoadObstacle> Obstacles, TConstArrayView<FLaneHold> Holds, float DeltaTime);
	void LookAhead(int32 CarIndex, FAhead& Out) const;
	float ObstacleGap(const FTrafficCar& Car, const FRoadObstacle& Obstacle) const;
	/** Distancia a la que hay que parar por un semáforo o un paso ocupado; infinita si no hace falta. */
	float StopGap(const FTrafficCar& Car, TConstArrayView<FLaneHold> Holds) const;
	bool MayTurn(int32 CarIndex) const;
	bool HasExit(int32 CarIndex) const;
	bool MustYield(int32 CarIndex, int32 Conflict) const;
	bool IsRedAhead(const FTrafficCar& Car) const;
	void Advance(FTrafficCar& Car, float DeltaTime);
	void CountRedLights(const FTrafficCar& Car, float From, float To);

	const FTrafficNetwork* Network = nullptr;
	TArray<FTrafficCarType> Types;
	TArray<FTrafficCar> Cars;
	/** Coches de cada carril, del más adelantado al último. */
	TArray<TArray<int32>> Occupants;
	/** Coches que han salido de cada carril y aún lo pisan con la cola. */
	TArray<TArray<int32>> Tails;
	/** Carriles que desembocan en cada uno. */
	TArray<TArray<int32>> Origins;
	/** Coche que tiene reservado cada giro. */
	TArray<TArray<int32>> Holders;
	FRandomStream Random;
	double Time = 0.0;
	float LongestWait = 0.0f;
	int32 RedLightsRun = 0;
	int32 Finished = 0;
	int32 Overlaps = 0;
};
