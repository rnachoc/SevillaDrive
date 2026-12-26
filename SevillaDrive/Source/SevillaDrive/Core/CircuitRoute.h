#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Info.h"
#include "CircuitRoute.generated.h"

/** Recorrido cerrado del circuito. Lo crea Tools/unreal/build_sevilla.py; no se edita a mano. */
UCLASS()
class SEVILLADRIVE_API ACircuitRoute : public AInfo
{
	GENERATED_BODY()

public:
	/** Eje de la calzada en el sentido de la marcha, a intervalos regulares. */
	UPROPERTY(EditAnywhere, Category = "Circuito")
	TArray<FVector> Points;
};

/** Cálculos sobre un recorrido cerrado, en metros. */
namespace CircuitMath
{
	/** Índice del punto más cercano entre el actual y los siguientes. Nunca retrocede. */
	int32 Advance(TConstArrayView<FVector2D> Points, int32 Index, const FVector2D& Position);

	/** Distancia de una posición al eje cerca de un punto. */
	double DistanceToRoute(TConstArrayView<FVector2D> Points, int32 Index, const FVector2D& Position);

	/** Punto del eje a cierta distancia por delante. */
	FVector2D PointAhead(TConstArrayView<FVector2D> Points, int32 Index, double DistanceM);

	/** Velocidad para tomar las curvas que vienen frenando a tiempo, sin pasar del máximo. */
	float SafeSpeedKmh(TConstArrayView<FVector2D> Points, int32 Index, float MaxKmh);
}
