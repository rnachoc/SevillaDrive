#pragma once

#include "CoreMinimal.h"

namespace SevillaUV
{
	constexpr float CmToM = 0.01f;
	/** A partir de esta inclinación la cara se trata como suelo. */
	constexpr float FloorNormalZ = 0.7f;

	/** Coordenadas de textura en metros: en planta para los suelos y a lo largo del muro para las paredes. */
	inline FVector2f Planar(const FVector3f& Position, const FVector3f& Normal)
	{
		const FVector3f Meters = Position * CmToM;
		if (FMath::Abs(Normal.Z) >= FloorNormalZ)
		{
			return FVector2f(Meters.X, Meters.Y);
		}
		const FVector2f Along = FVector2f(-Normal.Y, Normal.X).GetSafeNormal();
		return FVector2f(Meters.X * Along.X + Meters.Y * Along.Y, -Meters.Z);
	}
}
