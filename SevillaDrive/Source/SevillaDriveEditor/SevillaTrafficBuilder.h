#pragma once

#include "CoreMinimal.h"
#include "Kismet/BlueprintFunctionLibrary.h"
#include "SevillaTrafficBuilder.generated.h"

class ATrafficSystem;
class UAnimSequence;
class USkeletalMesh;
class USoundBase;
class UStaticMesh;

/** Rellena el actor de tráfico del mapa. Lo llama Tools/unreal/build_sevilla.py. */
UCLASS()
class SEVILLADRIVEEDITOR_API USevillaTrafficBuilder : public UBlueprintFunctionLibrary
{
	GENERATED_BODY()

public:
	/** Carriles, cruces, aceras y pasos a partir de traffic.json. */
	UFUNCTION(BlueprintCallable, Category = "Sevilla")
	static bool LoadTraffic(ATrafficSystem* System, const FString& Json);

	/** Sizes: largo, voladizo delantero, batalla, ancho, alto, radio y escala de rueda, en centímetros. */
	UFUNCTION(BlueprintCallable, Category = "Sevilla")
	static void AddTrafficModel(ATrafficSystem* System, UStaticMesh* Body, UStaticMesh* Wheel, const TArray<float>& Sizes, float Weight, bool bLarge, bool bWhite);

	/** Speeds: cm/s a los que avanzan la animación de andar y la de correr. */
	UFUNCTION(BlueprintCallable, Category = "Sevilla")
	static void AddPersonModel(ATrafficSystem* System, USkeletalMesh* Mesh, UAnimSequence* Walk, UAnimSequence* Run, UAnimSequence* Idle, float WalkSpeed, float RunSpeed);

	UFUNCTION(BlueprintCallable, Category = "Sevilla")
	static void SetCitySounds(ATrafficSystem* System, USoundBase* Background, USoundBase* Motor, USoundBase* Horn);

	UFUNCTION(BlueprintCallable, Category = "Sevilla")
	static void AddSignalHead(ATrafficSystem* System, const FTransform& Transform, int32 Color, int32 Controller, int32 Phase);

	UFUNCTION(BlueprintCallable, Category = "Sevilla")
	static void SetSignalLenses(ATrafficSystem* System, const TArray<UStaticMesh*>& Meshes);
};
