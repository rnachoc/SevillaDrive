#include "SevillaTrafficBuilder.h"
#include "TrafficFile.h"
#include "Animation/AnimSequence.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Sound/SoundBase.h"
#include "Traffic/CityAudioComponent.h"
#include "Traffic/CrowdComponent.h"
#include "Traffic/TrafficSystem.h"

DEFINE_LOG_CATEGORY_STATIC(LogSevillaTraffic, Log, All);

bool USevillaTrafficBuilder::LoadTraffic(ATrafficSystem* System, const FString& Json)
{
	FString Error;
	if (!System || !ReadTrafficNetwork(Json, System->Network, Error))
	{
		UE_LOG(LogSevillaTraffic, Error, TEXT("No se pudo cargar el tráfico: %s"), *Error);
		return false;
	}
	return true;
}

void USevillaTrafficBuilder::AddTrafficModel(ATrafficSystem* System, UStaticMesh* Body, UStaticMesh* Wheel, const TArray<float>& Sizes, float Weight, bool bLarge, bool bWhite)
{
	if (!System || !Body || !Wheel || Sizes.Num() != 7)
	{
		UE_LOG(LogSevillaTraffic, Error, TEXT("Faltan datos del vehículo %s."), *GetNameSafe(Body));
		return;
	}
	System->Models.Add({Body, Wheel, Sizes[0], Sizes[1], Sizes[2], Sizes[3], Sizes[4], Sizes[5], Sizes[6], Weight, bLarge, bWhite});
}

void USevillaTrafficBuilder::AddPersonModel(ATrafficSystem* System, USkeletalMesh* Mesh, UAnimSequence* Walk, UAnimSequence* Run, UAnimSequence* Idle, float WalkSpeed, float RunSpeed)
{
	if (!System || !Mesh || !Walk || !Run || !Idle || WalkSpeed <= 0.0f || RunSpeed <= 0.0f)
	{
		UE_LOG(LogSevillaTraffic, Error, TEXT("Faltan datos de la persona %s."), *GetNameSafe(Mesh));
		return;
	}
	System->Crowd->Models.Add({Mesh, Walk, Run, Idle, WalkSpeed, RunSpeed});
}

void USevillaTrafficBuilder::SetCitySounds(ATrafficSystem* System, USoundBase* Background, USoundBase* Motor, USoundBase* Horn)
{
	if (System)
	{
		System->Audio->Background = Background;
		System->Audio->Motor = Motor;
		System->Audio->Horn = Horn;
	}
}

void USevillaTrafficBuilder::AddSignalHead(ATrafficSystem* System, const FTransform& Transform, int32 Color, int32 Controller, int32 Phase)
{
	if (System && Color >= 0 && Color < 3 && System->Network.Controllers.IsValidIndex(Controller))
	{
		System->Network.Heads.Add({Transform, Color, Controller, Phase});
	}
}

void USevillaTrafficBuilder::SetSignalLenses(ATrafficSystem* System, const TArray<UStaticMesh*>& Meshes)
{
	if (System)
	{
		System->LensMeshes = TArray<TObjectPtr<UStaticMesh>>(Meshes);
	}
}
