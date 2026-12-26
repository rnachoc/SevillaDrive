#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Misc/AutomationTest.h"
#include "Vehicle/SportsCarMovementComponent.h"
#include "Vehicle/SportsCarPawn.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FWheelMeshesStandUprightTest, "SevillaDrive.Vehicle.WheelMeshesStandUpright",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FWheelMeshesStandUprightTest::RunTest(const FString& Parameters)
{
	const UClass* CarClass = LoadClass<ASportsCarPawn>(nullptr, TEXT("/Game/Cars/BP_SportsCar.BP_SportsCar_C"));
	if (!TestNotNull(TEXT("Clase del coche"), CarClass))
	{
		return false;
	}
	const ASportsCarPawn* Car = GetDefault<ASportsCarPawn>(const_cast<UClass*>(CarClass));
	USkeletalMesh* Skeleton = Car->GetMesh()->GetSkeletalMeshAsset();
	if (!TestNotNull(TEXT("Malla con huesos"), Skeleton) || !TestEqual(TEXT("Ruedas"), Car->GetWheelMeshes().Num(), 4))
	{
		return false;
	}

	const USportsCarConfig& Config = Car->GetSportsCarMovement()->GetConfig();
	for (int32 Index = 0; Index < Car->GetWheelMeshes().Num(); ++Index)
	{
		const UStaticMeshComponent* Wheel = Car->GetWheelMeshes()[Index];
		const USceneComponent* Hub = Car->GetWheelHubs()[Index];
		const FTransform Bone(Skeleton->GetComposedRefPoseMatrix(Hub->GetAttachSocketName()));
		const FTransform InCar = Wheel->GetRelativeTransform() * Hub->GetRelativeTransform() * Bone;
		const double OutwardSide = FMath::Sign(InCar.GetLocation().Y);
		const FVector Axle = InCar.TransformVector(FVector::YAxisVector);
		TestTrue(FString::Printf(TEXT("%s: eje horizontal y hacia fuera (%s)"), *Wheel->GetName(), *Axle.ToString()),
			Axle.Equals(FVector(0.0, OutwardSide, 0.0), 0.01));

		const UStaticMesh* Mesh = Wheel->GetStaticMesh();
		if (TestNotNull(TEXT("Malla de la rueda"), Mesh))
		{
			const float Radius = Index < 2 ? Config.FrontAxle.WheelRadius : Config.RearAxle.WheelRadius;
			TestEqual(TEXT("Radio de la malla y de la física"), static_cast<float>(Mesh->GetBoundingBox().GetExtent().Z), Radius, 0.2f);
			TestEqual(TEXT("La rueda apoya en el suelo del modelo"), static_cast<float>(InCar.GetLocation().Z), Radius, 0.2f);
		}
	}
	return true;
}

#endif
