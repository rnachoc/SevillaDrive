#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/AutomationTest.h"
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

	for (const UStaticMeshComponent* Wheel : Car->GetWheelMeshes())
	{
		const FTransform Bone(Skeleton->GetComposedRefPoseMatrix(Wheel->GetAttachSocketName()));
		const FTransform InCar = Wheel->GetRelativeTransform() * Bone;
		const double OutwardSide = FMath::Sign(InCar.GetLocation().Y);
		const FVector Axle = InCar.TransformVector(FVector::YAxisVector);
		TestTrue(FString::Printf(TEXT("%s: eje horizontal y hacia fuera (%s)"), *Wheel->GetName(), *Axle.ToString()),
			Axle.Equals(FVector(0.0, OutwardSide, 0.0), 0.01));
	}
	return true;
}

#endif
