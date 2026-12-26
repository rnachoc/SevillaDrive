#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "SevillaCarBuilder.generated.h"

class USkeletalMesh;
class UStaticMesh;

/** Crea el chasis físico del coche: esqueleto, malla con huesos y colisiones. Lo llama Tools/unreal/import_car.py. */
UCLASS()
class SEVILLADRIVEEDITOR_API USevillaCarBuilder : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/**
	 * Crea o sustituye SK_Car, SKM_Car y PA_Car en Folder. WheelCenters relaciona el hueso con el centro de la rueda, en cm.
	 * La malla es un cubo que no se dibuja: lo visible son las mallas estáticas del coche.
	 * Devuelve nulo si algo falla; el motivo queda en el registro.
	 */
	UFUNCTION(BlueprintCallable, Category = "Sevilla")
	static USkeletalMesh* BuildChassis(const FString& Folder, const TMap<FName, FVector>& WheelCenters, const TArray<FBox>& CollisionBoxes);

	/** Quita de la malla el origen del FBX: guarda la ruta en este PC y el repositorio es público. */
	UFUNCTION(BlueprintCallable, Category = "Sevilla")
	static void ForgetImportSource(UStaticMesh* Mesh);
};
