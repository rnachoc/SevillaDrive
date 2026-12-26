#include "SevillaCarBuilder.h"
#include "Animation/Skeleton.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "EditorFramework/AssetImportData.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "PhysicsEngine/SkeletalBodySetup.h"
#include "ReferenceSkeleton.h"
#include "StaticToSkeletalMeshConverter.h"
#include "UObject/Package.h"

DEFINE_LOG_CATEGORY_STATIC(LogSevillaCar, Log, All);

namespace
{
	/** Crea el asset desde cero. Si ya existe uno cargado, lo aparta para que no estorbe. */
	template <typename AssetType>
	AssetType* CreateFreshAsset(const FString& Folder, const TCHAR* Name)
	{
		UPackage* Package = CreatePackage(*(Folder / Name));
		Package->FullyLoad();
		if (UObject* Previous = StaticFindObject(nullptr, Package, Name))
		{
			Previous->Rename(nullptr, GetTransientPackage(), REN_DontCreateRedirectors | REN_NonTransactional);
		}
		AssetType* Asset = NewObject<AssetType>(Package, Name, RF_Public | RF_Standalone);
		FAssetRegistryModule::AssetCreated(Asset);
		Package->MarkPackageDirty();
		return Asset;
	}

	bool AddWheelBones(USkeleton& Skeleton, const TMap<FName, FVector>& WheelCenters)
	{
		FReferenceSkeletonModifier Modifier(&Skeleton);
		for (const TPair<FName, FVector>& Wheel : WheelCenters)
		{
			Modifier.Add(FMeshBoneInfo(Wheel.Key, Wheel.Key.ToString(), 0), FTransform(Wheel.Value));
		}
		return Modifier.GetRefBoneInfo().Num() == WheelCenters.Num() + 1;
	}

	void FillPhysicsAsset(UPhysicsAsset& Physics, USkeletalMesh& Mesh, const TArray<FBox>& CollisionBoxes)
	{
		USkeletalBodySetup* Body = NewObject<USkeletalBodySetup>(&Physics, NAME_None, RF_Transactional);
		Body->BoneName = Mesh.GetRefSkeleton().GetBoneName(0);
		Body->CollisionTraceFlag = CTF_UseSimpleAsComplex;
		for (const FBox& Box : CollisionBoxes)
		{
			const FVector Size = Box.GetSize();
			FKBoxElem Element(static_cast<float>(Size.X), static_cast<float>(Size.Y), static_cast<float>(Size.Z));
			Element.Center = Box.GetCenter();
			Body->AggGeom.BoxElems.Add(Element);
		}
		Body->CreatePhysicsMeshes();
		Physics.SkeletalBodySetups.Add(Body);
		Physics.UpdateBodySetupIndexMap();
		Physics.UpdateBoundsBodiesArray();
		Physics.SetPreviewMesh(&Mesh);
	}
}

USkeletalMesh* USevillaCarBuilder::BuildChassis(const FString& Folder, const TMap<FName, FVector>& WheelCenters, const TArray<FBox>& CollisionBoxes)
{
	const UStaticMesh* Cube = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (!Cube || WheelCenters.IsEmpty() || CollisionBoxes.IsEmpty())
	{
		UE_LOG(LogSevillaCar, Error, TEXT("Faltan el cubo del motor, las ruedas o las colisiones."));
		return nullptr;
	}

	USkeleton* Skeleton = CreateFreshAsset<USkeleton>(Folder, TEXT("SK_Car"));
	USkeletalMesh* Mesh = CreateFreshAsset<USkeletalMesh>(Folder, TEXT("SKM_Car"));
	// El centro del cubo está en el origen: ahí queda el hueso raíz.
	if (!FStaticToSkeletalMeshConverter::InitializeSkeletonFromStaticMesh(Skeleton, Cube, FVector(0.5))
		|| !AddWheelBones(*Skeleton, WheelCenters)
		|| !FStaticToSkeletalMeshConverter::InitializeSkeletalMeshFromStaticMesh(Mesh, Cube, Skeleton->GetReferenceSkeleton()))
	{
		UE_LOG(LogSevillaCar, Error, TEXT("No se pudo crear la malla con huesos en %s."), *Folder);
		return nullptr;
	}
	Mesh->SetSkeleton(Skeleton);
	Skeleton->MergeAllBonesToBoneTree(Mesh);
	Skeleton->SetPreviewMesh(Mesh);

	UPhysicsAsset* Physics = CreateFreshAsset<UPhysicsAsset>(Folder, TEXT("PA_Car"));
	FillPhysicsAsset(*Physics, *Mesh, CollisionBoxes);
	Mesh->SetPhysicsAsset(Physics);
	Mesh->PostEditChange();
	return Mesh;
}

void USevillaCarBuilder::ForgetImportSource(UStaticMesh* Mesh)
{
	if (!Mesh)
	{
		return;
	}
	Mesh->SetAssetImportData(nullptr);
	// Interchange deja otro registro en el paquete además del que apunta la malla.
	TArray<UObject*> Contents;
	GetObjectsWithPackage(Mesh->GetPackage(), Contents);
	for (UObject* Object : Contents)
	{
		if (UAssetImportData* Source = Cast<UAssetImportData>(Object))
		{
			Source->ClearFlags(RF_Public | RF_Standalone);
			Source->Rename(nullptr, GetTransientPackage(), REN_DontCreateRedirectors | REN_NonTransactional);
		}
	}
	Mesh->MarkPackageDirty();
}
