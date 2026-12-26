#pragma once

#include "CoreMinimal.h"

/** Una malla del pipeline de datos, en centímetros y con el eje Y hacia el sur. */
struct FSvqPart
{
	FString Name;
	FString Material;
	TArray<FVector3f> Vertices;
	TArray<FUintVector3> Triangles;
};

/** Formato que escribe Tools/geo/sevilla_geo/mesh.py. */
namespace SvqFile
{
	/** Devuelve false y explica el motivo si los datos están incompletos o dañados. */
	bool Parse(TConstArrayView<uint8> Bytes, TArray<FSvqPart>& OutParts, FString& OutError);
}
