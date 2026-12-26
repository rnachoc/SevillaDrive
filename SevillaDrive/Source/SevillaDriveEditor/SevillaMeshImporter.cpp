#include "SevillaMeshImporter.h"
#include "SvqFile.h"
#include "AssetRegistry/AssetRegistryModule.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInterface.h"
#include "MeshDescription.h"
#include "Misc/FileHelper.h"
#include "PhysicsEngine/BodySetup.h"
#include "StaticMeshAttributes.h"
#include "StaticMeshOperations.h"
#include "UObject/Package.h"

DEFINE_LOG_CATEGORY_STATIC(LogSevillaImport, Log, All);

namespace
{
	constexpr float CmToM = 0.01f;
	/** Paso de 1/8 cm, igual en todas las mallas para que las losetas vecinas encajen. */
	constexpr int32 NanitePositionPrecision = 3;

	/** Coordenadas de textura en metros, proyectadas según hacia dónde mira la cara. */
	FVector2f PlanarUV(const FVector3f& Position, const FVector3f& Normal)
	{
		const FVector3f Meters = Position * CmToM;
		const FVector3f Size = Normal.GetAbs();
		if (Size.Z >= Size.X && Size.Z >= Size.Y)
		{
			return FVector2f(Meters.X, Meters.Y);
		}
		return Size.X > Size.Y ? FVector2f(Meters.Y, -Meters.Z) : FVector2f(Meters.X, -Meters.Z);
	}

	FMeshDescription MakeMeshDescription(const FSvqPart& Part, bool bSharpEdges)
	{
		FMeshDescription Mesh;
		FStaticMeshAttributes Attributes(Mesh);
		Attributes.Register();
		Mesh.ReserveNewVertices(Part.Vertices.Num());
		Mesh.ReserveNewVertexInstances(Part.Triangles.Num() * 3);
		Mesh.ReserveNewTriangles(Part.Triangles.Num());

		TVertexAttributesRef<FVector3f> Positions = Attributes.GetVertexPositions();
		for (const FVector3f& Position : Part.Vertices)
		{
			Positions[Mesh.CreateVertex()] = Position;
		}

		const FPolygonGroupID Group = Mesh.CreatePolygonGroup();
		Attributes.GetPolygonGroupMaterialSlotNames()[Group] = FName(*Part.Material);
		TVertexInstanceAttributesRef<FVector2f> UVs = Attributes.GetVertexInstanceUVs();
		for (const FUintVector3& Triangle : Part.Triangles)
		{
			const FVector3f& A = Part.Vertices[Triangle.X];
			const FVector3f& B = Part.Vertices[Triangle.Y];
			const FVector3f& C = Part.Vertices[Triangle.Z];
			const FVector3f Normal = FVector3f::CrossProduct(C - A, B - A).GetSafeNormal();
			TStaticArray<FVertexInstanceID, 3> Corners;
			for (int32 Corner = 0; Corner < 3; ++Corner)
			{
				const uint32 Vertex = Triangle[Corner];
				Corners[Corner] = Mesh.CreateVertexInstance(FVertexID(static_cast<int32>(Vertex)));
				UVs.Set(Corners[Corner], 0, PlanarUV(Part.Vertices[Vertex], Normal));
			}
			Mesh.CreateTriangle(Group, Corners);
		}

		TEdgeAttributesRef<bool> Hard = Attributes.GetEdgeHardnesses();
		for (const FEdgeID Edge : Mesh.Edges().GetElementIDs())
		{
			Hard[Edge] = bSharpEdges;
		}
		FStaticMeshOperations::ComputeTriangleTangentsAndNormals(Mesh);
		FStaticMeshOperations::ComputeTangentsAndNormals(Mesh, EComputeNTBsFlags::Normals | EComputeNTBsFlags::Tangents | EComputeNTBsFlags::WeightedNTBs);
		return Mesh;
	}

	UStaticMesh* FindOrCreateMesh(const FString& Folder, const FString& Name)
	{
		const FString PackageName = Folder / Name;
		if (UStaticMesh* Existing = LoadObject<UStaticMesh>(nullptr, *(PackageName + TEXT(".") + Name), nullptr, LOAD_NoWarn | LOAD_Quiet))
		{
			return Existing;
		}
		UStaticMesh* Mesh = NewObject<UStaticMesh>(CreatePackage(*PackageName), *Name, RF_Public | RF_Standalone);
		FAssetRegistryModule::AssetCreated(Mesh);
		return Mesh;
	}

	void ApplySettings(UStaticMesh& Mesh)
	{
		FMeshBuildSettings& Build = Mesh.GetSourceModel(0).BuildSettings;
		Build.bRecomputeNormals = false;
		Build.bRecomputeTangents = false;
		Build.bGenerateLightmapUVs = false;
		Build.bUseFullPrecisionUVs = true;
		// Los triángulos muy finos cierran la superficie: si se quitan quedan rendijas.
		Build.bRemoveDegenerates = false;

		FMeshNaniteSettings Nanite = Mesh.GetNaniteSettings();
		Nanite.bEnabled = true;
		Nanite.PositionPrecision = NanitePositionPrecision;
		Nanite.FallbackTarget = ENaniteFallbackTarget::PercentTriangles;
		Nanite.FallbackPercentTriangles = 1.0f;
		Mesh.SetNaniteSettings(Nanite);

		if (!Mesh.GetBodySetup())
		{
			Mesh.CreateBodySetup();
		}
		Mesh.GetBodySetup()->CollisionTraceFlag = CTF_UseComplexAsSimple;
		Mesh.GetBodySetup()->InvalidatePhysicsData();
	}

	bool LoadParts(const FString& FilePath, const TMap<FString, UMaterialInterface*>& Materials, TArray<FSvqPart>& OutParts)
	{
		TArray<uint8> Bytes;
		if (!FFileHelper::LoadFileToArray(Bytes, *FilePath))
		{
			UE_LOG(LogSevillaImport, Error, TEXT("No se pudo leer %s."), *FilePath);
			return false;
		}
		FString Error;
		if (!SvqFile::Parse(Bytes, OutParts, Error))
		{
			UE_LOG(LogSevillaImport, Error, TEXT("%s: %s."), *FilePath, *Error);
			return false;
		}
		for (const FSvqPart& Part : OutParts)
		{
			if (!Materials.FindRef(Part.Material))
			{
				UE_LOG(LogSevillaImport, Error, TEXT("%s: falta el material '%s' de %s."), *FilePath, *Part.Material, *Part.Name);
				return false;
			}
		}
		return true;
	}
}

TArray<UStaticMesh*> USevillaMeshImporter::ImportMeshes(const FString& FilePath, const FString& Folder, const TMap<FString, UMaterialInterface*>& Materials, const TArray<FString>& SharpMaterials)
{
	TArray<FSvqPart> Parts;
	if (!LoadParts(FilePath, Materials, Parts))
	{
		return {};
	}

	TArray<UStaticMesh*> Meshes;
	Meshes.Reserve(Parts.Num());
	for (const FSvqPart& Part : Parts)
	{
		UStaticMesh* Mesh = FindOrCreateMesh(Folder, Part.Name);
		const FName Slot(*Part.Material);
		Mesh->SetNumSourceModels(1);
		Mesh->SetStaticMaterials({ FStaticMaterial(Materials.FindRef(Part.Material), Slot, Slot) });
		ApplySettings(*Mesh);
		Mesh->CreateMeshDescription(0, MakeMeshDescription(Part, SharpMaterials.Contains(Part.Material)));
		Mesh->CommitMeshDescription(0);
		Meshes.Add(Mesh);
	}

	TArray<FText> Errors;
	UStaticMesh::FBuildParameters Parameters;
	Parameters.bInSilent = true;
	Parameters.OutErrors = &Errors;
	UStaticMesh::BatchBuild(Meshes, Parameters);
	for (const FText& Error : Errors)
	{
		UE_LOG(LogSevillaImport, Error, TEXT("%s: %s"), *FilePath, *Error.ToString());
	}
	if (!Errors.IsEmpty())
	{
		return {};
	}
	for (UStaticMesh* Mesh : Meshes)
	{
		Mesh->MarkPackageDirty();
	}
	return Meshes;
}
