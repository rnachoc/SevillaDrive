#pragma once

#include "CoreMinimal.h"
#include "TrafficNetwork.generated.h"

/** Línea de detención: distancia desde el principio del carril, cruce y fase que la gobiernan. */
USTRUCT()
struct FTrafficStop
{
	GENERATED_BODY()

	UPROPERTY()
	float Distance = 0.0f;

	UPROPERTY()
	int32 Controller = 0;

	UPROPERTY()
	int32 Phase = 0;
};

/** Línea recorrida a pasos cortos, con la distancia acumulada en cada punto. */
USTRUCT()
struct SEVILLADRIVE_API FTrafficPath
{
	GENERATED_BODY()

	UPROPERTY()
	TArray<FVector> Points;

	UPROPERTY()
	TArray<float> Distances;

	/** Calcula las distancias a partir de los puntos. */
	void Measure();
	float Length() const { return Distances.IsEmpty() ? 0.0f : Distances.Last(); }
	FVector At(float Distance) const;
	/** Dirección horizontal de avance. */
	FVector Direction(float Distance) const;
};

/** Carril o giro. Las distancias son centímetros y las velocidades, cm/s. */
USTRUCT()
struct SEVILLADRIVE_API FTrafficLane
{
	GENERATED_BODY()

	UPROPERTY()
	FTrafficPath Path;

	UPROPERTY()
	float Speed = 1000.0f;

	UPROPERTY()
	int32 Rank = 0;

	UPROPERTY()
	bool bTurn = false;

	UPROPERTY()
	bool bSource = false;

	UPROPERTY()
	TArray<int32> Next;

	UPROPERTY()
	TArray<int32> Conflicts;

	UPROPERTY()
	TArray<FTrafficStop> Stops;
};

/** Punto de un carril cortado por un paso de peatones. */
USTRUCT()
struct FLanePoint
{
	GENERATED_BODY()

	UPROPERTY()
	int32 Lane = 0;

	UPROPERTY()
	float Distance = 0.0f;
};

USTRUCT()
struct FFootpath
{
	GENERATED_BODY()

	UPROPERTY()
	FTrafficPath Path;

	UPROPERTY()
	bool bLoop = false;
};

USTRUCT()
struct FFootCrossing
{
	GENERATED_BODY()

	/** Recorrido y distancia en los que empieza y acaba. */
	UPROPERTY()
	TArray<FLanePoint> Ends;

	UPROPERTY()
	FTrafficPath Path;

	UPROPERTY()
	TArray<FLanePoint> Lanes;

	/** Semáforos de los coches que tienen que estar en rojo para cruzar. */
	UPROPERTY()
	TArray<FTrafficStop> Signals;
};

/** Lente de un semáforo de la calle. */
USTRUCT()
struct FSignalHead
{
	GENERATED_BODY()

	UPROPERTY()
	FTransform Transform;

	/** 0 rojo, 1 ámbar, 2 verde. */
	UPROPERTY()
	int32 Color = 0;

	UPROPERTY()
	int32 Controller = 0;

	UPROPERTY()
	int32 Phase = 0;
};

USTRUCT()
struct SEVILLADRIVE_API FTrafficNetwork
{
	GENERATED_BODY()

	UPROPERTY()
	TArray<FTrafficLane> Lanes;

	/** Número de fases de cada cruce. */
	UPROPERTY()
	TArray<int32> Controllers;

	UPROPERTY()
	TArray<FFootpath> Walks;

	UPROPERTY()
	TArray<FFootCrossing> Crossings;

	UPROPERTY()
	TArray<FSignalHead> Heads;
};
