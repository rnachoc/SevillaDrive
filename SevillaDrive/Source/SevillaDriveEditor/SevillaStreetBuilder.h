#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "SevillaStreetBuilder.generated.h"

class AActor;
class UInstancedStaticMeshComponent;
class UStaticMesh;
class UTexture;

/** Prepara y coloca las piezas de la calle. Lo llama Tools/unreal/build_sevilla.py. */
UCLASS()
class SEVILLADRIVEEDITOR_API USevillaStreetBuilder : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Da a la malla coordenadas de textura en metros y su colisión: las cajas indicadas o, sin ellas, la propia malla.
	 * Con bKeepUVs conserva las coordenadas del archivo.
	 * Devuelve false si la malla no tiene geometría de origen.
	 */
	UFUNCTION(BlueprintCallable, Category = "Sevilla")
	static bool PreparePiece(UStaticMesh* Mesh, const TArray<FBox>& CollisionBoxes, bool bKeepUVs = false);

	/** Añade a Actor un componente con una copia de Mesh por cada posición, en coordenadas del actor. */
	UFUNCTION(BlueprintCallable, Category = "Sevilla")
	static UInstancedStaticMeshComponent* AddInstances(AActor* Actor, UStaticMesh* Mesh, const TArray<FTransform>& Transforms, bool bCollision);

	/** Quita de la textura la ruta del fichero de origen en este PC: el repositorio es público. */
	UFUNCTION(BlueprintCallable, Category = "Sevilla")
	static void ForgetTextureSource(UTexture* Texture);
};
