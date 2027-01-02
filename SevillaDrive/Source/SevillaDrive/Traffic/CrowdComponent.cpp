#include "Traffic/CrowdComponent.h"
#include "Traffic/TrafficNetwork.h"
#include "Animation/AnimSequence.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"

namespace
{
	constexpr float SampleStepCm = 150.0f;
	constexpr float BodyRadius = 35.0f;
	constexpr float BodyHalfHeight = 70.0f;
	/** Por encima de los bordillos. */
	constexpr float BodyCenterZ = 110.0f;
	constexpr float WaistZ = 90.0f;
	constexpr float NearCm = 4000.0f;
	constexpr float FarCm = 12000.0f;
	constexpr float StillSpeed = 20.0f;
	constexpr float RunningSpeed = 250.0f;
	/** La malla mira hacia +Y. */
	constexpr float MeshYaw = -90.0f;
	const float Offsets[] = {0.0f, 80.0f, -80.0f, 160.0f, -160.0f};
}

void UCrowdComponent::Start(const FTrafficNetwork& Network, const FVector& Center)
{
	if (Models.IsEmpty() || Network.Walks.IsEmpty())
	{
		return;
	}
	Query = FCollisionQueryParams(SCENE_QUERY_STAT(CrowdSpace), false, GetOwner());
	for (TActorIterator<APawn> It(GetWorld()); It; ++It)
	{
		Query.AddIgnoredActor(*It);
	}
	Simulation.Start(Network, PeopleCount, 11);
	Simulation.SetClearance(MeasureClearance(Network));
	Simulation.Scatter(Center, FarCm);
	CreateBodies();
}

TArray<TArray<FWalkClearance>> UCrowdComponent::MeasureClearance(const FTrafficNetwork& Network) const
{
	const FCollisionShape Body = FCollisionShape::MakeCapsule(BodyRadius, BodyHalfHeight);
	TArray<TArray<FWalkClearance>> Result;
	for (const FFootpath& Walk : Network.Walks)
	{
		TArray<FWalkClearance>& Samples = Result.AddDefaulted_GetRef();
		const int32 Count = FMath::Max(FMath::CeilToInt32(Walk.Path.Length() / SampleStepCm) + 1, 2);
		for (int32 Index = 0; Index < Count; ++Index)
		{
			const float Distance = Walk.Path.Length() * Index / (Count - 1);
			const FVector Direction = Walk.Path.Direction(Distance);
			const FVector Right = FVector(-Direction.Y, Direction.X, 0.0).GetSafeNormal();
			const FVector Spot = Walk.Path.At(Distance) + FVector(0.0, 0.0, BodyCenterZ);
			FWalkClearance Free{0.0f, true};
			for (const float Offset : Offsets)
			{
				if (!GetWorld()->OverlapBlockingTestByChannel(Spot + Right * Offset, FQuat::Identity, ECC_Pawn, Body, Query))
				{
					Free = {Offset, false};
					break;
				}
			}
			Samples.Add(Free);
		}
	}
	return Result;
}

void UCrowdComponent::CreateBodies()
{
	const int32 Count = Simulation.GetPeople().Num();
	Playing.SetNum(Count);
	for (int32 Index = 0; Index < Count; ++Index)
	{
		USkeletalMeshComponent* Body = NewObject<USkeletalMeshComponent>(GetOwner());
		Body->SetMobility(EComponentMobility::Movable);
		Body->SetupAttachment(GetOwner()->GetRootComponent());
		Body->SetSkeletalMeshAsset(Models[Index % Models.Num()].Mesh);
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		// La pose solo se calcula para quien se ve, y de lejos con menos frecuencia.
		Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::OnlyTickPoseWhenRendered;
		Body->bEnableUpdateRateOptimizations = true;
		Body->SetAnimationMode(EAnimationMode::AnimationSingleNode);
		Body->RegisterComponent();
		Bodies.Add(Body);
		Pose(Index);
	}
}

void UCrowdComponent::Step(float DeltaTime, const FTrafficSimulation& Traffic, TConstArrayView<FRoadObstacle> Obstacles, const FVector& Center, FSightTest IsSeen)
{
	if (Bodies.IsEmpty())
	{
		return;
	}
	Simulation.Step(DeltaTime, Traffic, Obstacles, [this](const FVector& From, const FVector& To)
	{
		const FVector Waist(0.0, 0.0, WaistZ);
		return !GetWorld()->LineTraceTestByChannel(From + Waist, To + Waist, ECC_Pawn, Query);
	});
	Simulation.Recycle(Center, NearCm, FarCm, IsSeen);
	for (int32 Index = 0; Index < Bodies.Num(); ++Index)
	{
		Pose(Index);
	}
}

void UCrowdComponent::Pose(int32 Index)
{
	const FPedestrian& Person = Simulation.GetPeople()[Index];
	USkeletalMeshComponent* Body = Bodies[Index];
	Body->SetVisibility(Person.IsActive());
	if (!Person.IsActive())
	{
		return;
	}
	const FPersonModel& Model = Models[Index % Models.Num()];
	const bool bStill = Person.Speed < StillSpeed;
	const bool bRunning = Person.Speed > RunningSpeed;
	UAnimSequence* Wanted = bStill ? Model.Idle : bRunning ? Model.Run : Model.Walk;
	if (Playing[Index] != Wanted)
	{
		Playing[Index] = Wanted;
		Body->PlayAnimation(Wanted, true);
		// Cada uno empieza en un punto distinto para que no vayan al paso.
		Body->SetPosition(FMath::Fmod(Index * 0.37f, 1.0f) * Wanted->GetPlayLength(), false);
	}
	Body->SetPlayRate(bStill ? 1.0f : FMath::Clamp(Person.Speed / (bRunning ? Model.RunSpeed : Model.WalkSpeed), 0.5f, 2.5f));
	Body->SetWorldLocationAndRotation(Person.Location, FRotator(0.0, Person.Forward.Rotation().Yaw + MeshYaw, 0.0));
}
