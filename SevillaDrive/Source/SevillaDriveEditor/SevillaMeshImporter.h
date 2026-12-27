#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "SevillaMeshImporter.generated.h"

class UMaterialInterface;
class UStaticMesh;

/** Crea las mallas del mapa a partir de los datos generados. Lo llama Tools/unreal/build_sevilla.py. */
UCLASS()
class SEVILLADRIVEEDITOR_API USevillaMeshImporter : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Crea o sustituye en Folder una malla por cada pieza del fichero.
	 * Materials relaciona el nombre de material del fichero con el asset. SharpMaterials son los que llevan aristas vivas.
	 * El suelo va sin bNanite: su simplificación se come las tiras finas, como los bordillos.
	 * Devuelve una lista vacía si algo falla; el motivo queda en el registro.
	 */
	UFUNCTION(BlueprintCallable, Category = "Sevilla")
	static TArray<UStaticMesh*> ImportMeshes(const FString& FilePath, const FString& Folder, const TMap<FString, UMaterialInterface*>& Materials, const TArray<FString>& SharpMaterials, bool bNanite = true);
};
