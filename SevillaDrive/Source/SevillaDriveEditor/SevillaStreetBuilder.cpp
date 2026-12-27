#include "SevillaStreetBuilder.h"
#include "PlanarUV.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/CollisionProfile.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture.h"
#include "EditorFramework/AssetImportData.h"
#include "GameFramework/Actor.h"
#include "MeshDescription.h"
#include "PhysicsEngine/BodySetup.h"
#include "StaticMeshAttributes.h"

DEFINE_LOG_CATEGORY_STATIC(LogSevillaStreet, Log, All);

bool USevillaStreetBuilder::PreparePiece(UStaticMesh* Mesh, const TArray<FBox>& CollisionBoxes, bool bKeepUVs)
{
	FMeshDescription* Description = Mesh ? Mesh->GetMeshDescription(0) : nullptr;
	if (!Description)
	{
		UE_LOG(LogSevillaStreet, Error, TEXT("%s no tiene geometría de origen."), *GetNameSafe(Mesh));
		return false;
	}

	FStaticMeshAttributes Attributes(*Description);
	const TVertexAttributesRef<FVector3f> Positions = Attributes.GetVertexPositions();
	TVertexInstanceAttributesRef<FVector2f> UVs = Attributes.GetVertexInstanceUVs();
	for (const FTriangleID Triangle : Description->Triangles().GetElementIDs())
	{
		if (bKeepUVs)
		{
			break;
		}
		const TArrayView<const FVertexInstanceID> Corners = Description->GetTriangleVertexInstances(Triangle);
		const FVector3f A = Positions[Description->GetVertexInstanceVertex(Corners[0])];
		const FVector3f B = Positions[Description->GetVertexInstanceVertex(Corners[1])];
		const FVector3f C = Positions[Description->GetVertexInstanceVertex(Corners[2])];
		const FVector3f Normal = FVector3f::CrossProduct(C - A, B - A).GetSafeNormal();
		for (const FVertexInstanceID Corner : Corners)
		{
			UVs.Set(Corner, 0, SevillaUV::Planar(Positions[Description->GetVertexInstanceVertex(Corner)], Normal));
		}
	}
	Mesh->CommitMeshDescription(0);

	FMeshBuildSettings& Build = Mesh->GetSourceModel(0).BuildSettings;
	Build.bUseFullPrecisionUVs = true;
	Build.bRecomputeTangents = true;

	if (!Mesh->GetBodySetup())
	{
		Mesh->CreateBodySetup();
	}
	UBodySetup* Body = Mesh->GetBodySetup();
	Body->RemoveSimpleCollision();
	for (const FBox& Box : CollisionBoxes)
	{
		const FVector Size = Box.GetSize();
		FKBoxElem Element(Size.X, Size.Y, Size.Z);
		Element.Center = Box.GetCenter();
		Body->AggGeom.BoxElems.Add(Element);
	}
	Body->CollisionTraceFlag = CollisionBoxes.IsEmpty() ? CTF_UseComplexAsSimple : CTF_UseSimpleAsComplex;
	Body->InvalidatePhysicsData();

	Mesh->Build(true);
	Mesh->MarkPackageDirty();
	return true;
}

UInstancedStaticMeshComponent* USevillaStreetBuilder::AddInstances(AActor* Actor, UStaticMesh* Mesh, const TArray<FTransform>& Transforms, bool bCollision)
{
	if (!Actor || !Mesh || !Actor->GetRootComponent())
	{
		UE_LOG(LogSevillaStreet, Error, TEXT("Faltan el actor o la malla para colocar %s."), *GetNameSafe(Mesh));
		return nullptr;
	}

	const FName Name = MakeUniqueObjectName(Actor, UInstancedStaticMeshComponent::StaticClass(), Mesh->GetFName());
	UInstancedStaticMeshComponent* Component = NewObject<UInstancedStaticMeshComponent>(Actor, Name, RF_Transactional);
	Component->SetMobility(EComponentMobility::Static);
	Component->SetupAttachment(Actor->GetRootComponent());
	Component->SetStaticMesh(Mesh);
	Component->SetCollisionProfileName(bCollision ? UCollisionProfile::BlockAll_ProfileName : UCollisionProfile::NoCollision_ProfileName);
	Actor->AddInstanceComponent(Component);
	Component->RegisterComponent();
	Component->AddInstances(Transforms, false);
	return Component;
}

void USevillaStreetBuilder::ForgetTextureSource(UTexture* Texture)
{
	if (!Texture)
	{
		return;
	}
	Texture->AssetImportData = nullptr;
	TArray<UObject*> Contents;
	GetObjectsWithPackage(Texture->GetPackage(), Contents);
	for (UObject* Object : Contents)
	{
		if (UAssetImportData* Source = Cast<UAssetImportData>(Object))
		{
			Source->ClearFlags(RF_Public | RF_Standalone);
			Source->Rename(nullptr, GetTransientPackage(), REN_DontCreateRedirectors | REN_NonTransactional);
		}
	}
}
