#pragma once

#include "CoreMinimal.h"
#include "ChaosVehicleWheel.h"
#include "SportsCarWheels.generated.h"

struct FSportsCarAxle;

/** Rueda del coche: qué hace cada eje. Los valores numéricos llegan de USportsCarConfig. */
UCLASS(Abstract)
class USportsCarWheel : public UChaosVehicleWheel
{
	GENERATED_BODY()

public:
	USportsCarWheel(const FObjectInitializer& ObjectInitializer);

	void ApplyAxle(const FSportsCarAxle& Axle);
};

UCLASS()
class USportsCarFrontWheel : public USportsCarWheel
{
	GENERATED_BODY()

public:
	USportsCarFrontWheel(const FObjectInitializer& ObjectInitializer);
};

UCLASS()
class USportsCarRearWheel : public USportsCarWheel
{
	GENERATED_BODY()

public:
	USportsCarRearWheel(const FObjectInitializer& ObjectInitializer);
};
