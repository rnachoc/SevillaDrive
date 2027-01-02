#include "Traffic/TrafficSystem.h"
#include "Traffic/CityAudioComponent.h"
#include "Traffic/CrowdComponent.h"
#include "Traffic/TrafficMath.h"
#include "SevillaDrive.h"
#include "Algo/MaxElement.h"
#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "PhysicalMaterials/PhysicalMaterial.h"
#include "Kismet/GameplayStatics.h"

namespace
{
	constexpr float SubstepSeconds = 1.0f / 30.0f;
	constexpr float NearCm = 9000.0f;
	constexpr float FarCm = 38000.0f;
	constexpr float SnapCm = 150.0f;
	constexpr int32 BlockerCount = 10;
	constexpr float BlockerReachCm = 4000.0f;
	constexpr int32 WreckCount = 4;
	constexpr float PlayerHalfLength = 238.0f;
	constexpr float PlayerHalfWidth = 95.0f;
	constexpr float ImpactSpeed = 250.0f;
	constexpr int32 CustomFloats = 4;
	constexpr float TrackCm = 12.5f;

	/** Colores habituales de un coche, los más comunes repetidos. */
	const FLinearColor Paints[] = {
		{0.72f, 0.72f, 0.70f}, {0.72f, 0.72f, 0.70f}, {0.72f, 0.72f, 0.70f}, {0.28f, 0.29f, 0.30f}, {0.28f, 0.29f, 0.30f}, {0.07f, 0.075f, 0.08f}, {0.07f, 0.075f, 0.08f},
		{0.008f, 0.008f, 0.009f}, {0.015f, 0.045f, 0.16f}, {0.30f, 0.015f, 0.012f}, {0.08f, 0.008f, 0.012f}, {0.40f, 0.33f, 0.22f}};

	const FTransform Hidden(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector);

	UInstancedStaticMeshComponent* MakeInstances(AActor* Owner, UStaticMesh* Mesh, int32 Count, USceneComponent* Parent)
	{
		UInstancedStaticMeshComponent* Result = NewObject<UInstancedStaticMeshComponent>(Owner);
		Result->SetMobility(EComponentMobility::Movable);
		Result->SetupAttachment(Parent);
		Result->SetStaticMesh(Mesh);
		Result->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Result->SetNumCustomDataFloats(CustomFloats);
		Result->RegisterComponent();
		TArray<FTransform> Start;
		Start.Init(Hidden, Count);
		Result->AddInstances(Start, false);
		return Result;
	}

	/** Sitio de la rueda `Corner` (0 a 3) respecto al coche, girada `Angle` radianes. */
	FTransform WheelPlace(const FTrafficModel& Model, int32 Corner, float Angle)
	{
		const float X = (Corner < 2 ? 0.5f : -0.5f) * Model.WheelBase;
		const bool bRight = (Corner & 1) != 0;
		const float Y = (Model.Width * 0.5f - TrackCm) * (bRight ? 1.0f : -1.0f);
		const FQuat Face(FVector::UpVector, bRight ? UE_PI : 0.0f);
		return FTransform(FQuat(FVector::YAxisVector, Angle) * Face, FVector(X, Y, Model.WheelRadius), FVector(Model.WheelScale, 1.0, Model.WheelScale));
	}
}

ATrafficSystem::ATrafficSystem()
{
	PrimaryActorTick.bCanEverTick = true;
	// Antes de la física, para que las cajas de los coches lleguen a tiempo.
	PrimaryActorTick.TickGroup = TG_PrePhysics;
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Raiz"));
	Crowd = CreateDefaultSubobject<UCrowdComponent>(TEXT("Peatones"));
	Audio = CreateDefaultSubobject<UCityAudioComponent>(TEXT("Sonido"));
}

void ATrafficSystem::BeginPlay()
{
	Super::BeginPlay();
	if (Models.IsEmpty() || Network.Lanes.IsEmpty())
	{
		UE_LOG(LogSevillaDrive, Error, TEXT("El tráfico no tiene coches o carriles: regenera el mapa."));
		SetActorTickEnabled(false);
		return;
	}
	SnapToGround();
	TArray<FTrafficCarType> Types;
	for (const FTrafficModel& Model : Models)
	{
		Types.Add({Model.Length, Model.FrontOverhang, Model.WheelBase, Model.Weight, Model.bLarge});
	}
	Simulation.Start(Network, Types, CarCount, 7);
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	Simulation.Scatter(Player ? Player->GetActorLocation() : Network.Lanes[0].Path.At(0.0f), FarCm);
	CreateCarMeshes();
	CreateSignals();
	CreateBlockers();
	CreateWrecks();
	Audio->Start();
	Crowd->Start(Network, Player ? Player->GetActorLocation() : Network.Lanes[0].Path.At(0.0f));
}

void ATrafficSystem::SnapToGround()
{
	FCollisionQueryParams Query(SCENE_QUERY_STAT(TrafficGround), true);
	// Solo interesa el suelo: fuera farolas, árboles, bancos y coches aparcados.
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		if (It->FindComponentByClass<UInstancedStaticMeshComponent>() || It->IsA<APawn>())
		{
			Query.AddIgnoredActor(*It);
		}
	}
	const auto Snap = [&](FTrafficPath& Path)
	{
		for (FVector& Point : Path.Points)
		{
			FHitResult Hit;
			if (GetWorld()->LineTraceSingleByChannel(Hit, Point + FVector(0.0, 0.0, SnapCm), Point - FVector(0.0, 0.0, SnapCm), ECC_WorldStatic, Query))
			{
				Point.Z = Hit.ImpactPoint.Z;
			}
		}
		Path.Measure();
	};
	for (FTrafficLane& Lane : Network.Lanes)
	{
		Snap(Lane.Path);
	}
	for (FFootpath& Walk : Network.Walks)
	{
		Snap(Walk.Path);
	}
	for (FFootCrossing& Crossing : Network.Crossings)
	{
		Snap(Crossing.Path);
	}
}

void ATrafficSystem::CreateCarMeshes()
{
	const TArray<FTrafficCar>& Cars = Simulation.GetCars();
	TArray<int32> Counts;
	Counts.Init(0, Models.Num());
	Slots.SetNum(Cars.Num());
	for (int32 Index = 0; Index < Cars.Num(); ++Index)
	{
		Slots[Index] = Counts[Cars[Index].Type]++;
	}
	for (int32 Model = 0; Model < Models.Num(); ++Model)
	{
		Bodies.Add(MakeInstances(this, Models[Model].Body, Counts[Model], RootComponent));
		Wheels.Add(MakeInstances(this, Models[Model].Wheel, Counts[Model] * 4, RootComponent));
	}
	PaintedSerial.Init(-1, Cars.Num());
	Spin.Init(0.0f, Cars.Num());
}

void ATrafficSystem::CreateSignals()
{
	TArray<int32> Counts;
	Counts.Init(0, 3);
	for (const FSignalHead& Head : Network.Heads)
	{
		LensSlots.Add(Counts[Head.Color]++);
	}
	LensLit.Init(false, Network.Heads.Num());
	for (int32 Color = 0; Color < LensMeshes.Num(); ++Color)
	{
		Lenses.Add(MakeInstances(this, LensMeshes[Color], Counts[Color], RootComponent));
		Lenses.Last()->SetCastShadow(false);
	}
}

void ATrafficSystem::CreateBlockers()
{
	Blockers.SetNum(BlockerCount);
	for (FTrafficBlocker& Blocker : Blockers)
	{
		Blocker.Box = NewObject<UBoxComponent>(this);
		Blocker.Box->SetMobility(EComponentMobility::Movable);
		Blocker.Box->SetupAttachment(RootComponent);
		Blocker.Box->SetCollisionProfileName(TEXT("BlockAllDynamic"));
		Blocker.Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Blocker.Box->RegisterComponent();
	}
}

void ATrafficSystem::CreateWrecks()
{
	Wreckage.SetNum(WreckCount);
	// Poco rozamiento: la caja hace de coche sobre ruedas y tiene que dejarse apartar.
	UPhysicalMaterial* Rolling = NewObject<UPhysicalMaterial>(this);
	Rolling->Friction = 0.25f;
	Rolling->StaticFriction = 0.25f;
	Rolling->bOverrideFrictionCombineMode = true;
	Rolling->FrictionCombineMode = EFrictionCombineMode::Min;
	for (FTrafficWreck& Wreck : Wreckage)
	{
		Wreck.Box = NewObject<UBoxComponent>(this);
		Wreck.Box->SetMobility(EComponentMobility::Movable);
		Wreck.Box->SetCollisionProfileName(TEXT("PhysicsActor"));
		Wreck.Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Wreck.Box->SetLinearDamping(0.6f);
		Wreck.Box->SetAngularDamping(1.2f);
		Wreck.Box->SetPhysMaterialOverride(Rolling);
		Wreck.Box->RegisterComponent();
		Wreck.Body = MakeInstances(this, Models[0].Body, 1, Wreck.Box);
		Wreck.Wheels = MakeInstances(this, Models[0].Wheel, 4, Wreck.Box);
		Wreck.Box->SetVisibility(false, true);
	}
}

void ATrafficSystem::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	const float Step = FMath::Min(DeltaTime, 0.1f);
	const APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	GatherObstacles(Player);
	StepSimulation(Step);
	Simulation.Recycle(Player ? Player->GetActorLocation() : FVector::ZeroVector, NearCm, FarCm, [this](const FVector& Spot) { return IsSeen(Spot); });
	CheckImpacts(Player);
	UpdateCars(Step);
	UpdateBlockers(Player);
	UpdateWrecks(Player, Step);
	UpdateSignals();
	Crowd->Step(Step, Simulation, Obstacles, Player ? Player->GetActorLocation() : FVector::ZeroVector, [this](const FVector& Spot) { return IsSeen(Spot); });
	Holds.Reset();
	Holds.Append(Crowd->GetHolds());
	UpdateSound(Player);
	Report();
}

void ATrafficSystem::GatherObstacles(const APawn* Player)
{
	Obstacles.Reset();
	if (Player)
	{
		Obstacles.Add({Player->GetActorLocation(), Player->GetActorForwardVector(), Player->GetVelocity(), PlayerHalfLength, PlayerHalfWidth, true});
	}
	for (const FTrafficWreck& Wreck : Wreckage)
	{
		if (Wreck.bActive)
		{
			const FTrafficModel& Model = Models[Wreck.Model];
			Obstacles.Add({Wreck.Box->GetComponentLocation(), Wreck.Box->GetForwardVector(), Wreck.Box->GetPhysicsLinearVelocity(), Model.Length * 0.5f, Model.Width * 0.5f, false});
		}
	}
}

void ATrafficSystem::StepSimulation(float DeltaTime)
{
	const int32 Substeps = FMath::Max(FMath::CeilToInt32(DeltaTime / SubstepSeconds - 0.01f), 1);
	for (int32 Substep = 0; Substep < Substeps; ++Substep)
	{
		Simulation.Step(DeltaTime / Substeps, Obstacles, Holds);
	}
}

bool ATrafficSystem::IsSeen(const FVector& Spot) const
{
	const APlayerController* Controller = GetWorld()->GetFirstPlayerController();
	if (!Controller)
	{
		return false;
	}
	FVector Eye;
	FRotator Look;
	Controller->GetPlayerViewPoint(Eye, Look);
	const FVector Target = Spot + FVector(0.0, 0.0, 150.0);
	const double Distance = FVector::Dist(Eye, Target);
	if (Distance < 2500.0)
	{
		return true;
	}
	if (Distance > FarCm * 0.8f || ((Target - Eye) / Distance | Look.Vector()) < 0.45)
	{
		return false;
	}
	FCollisionQueryParams Query(SCENE_QUERY_STAT(TrafficSight), false, this);
	Query.AddIgnoredActor(Controller->GetPawn());
	return !GetWorld()->LineTraceTestByChannel(Eye, Target, ECC_Visibility, Query);
}

FTransform ATrafficSystem::CarPose(const FTrafficCar& Car) const
{
	const FTrafficModel& Model = Models[Car.Type];
	const FVector Front = Simulation.PointBehind(Car, Model.FrontOverhang);
	const FVector Rear = Simulation.PointBehind(Car, Model.FrontOverhang + Model.WheelBase);
	return FTransform((Front - Rear).Rotation(), (Front + Rear) * 0.5);
}

void ATrafficSystem::PaintCar(int32 CarIndex, UInstancedStaticMeshComponent* Body, int32 Instance) const
{
	const FTrafficCar& Car = Simulation.GetCars()[CarIndex];
	const uint32 Pick = HashCombine(GetTypeHash(CarIndex), GetTypeHash(Car.Serial)) % UE_ARRAY_COUNT(Paints);
	const FLinearColor Color = Models[Car.Type].bWhite ? Paints[0] : Paints[Pick];
	Body->SetCustomDataValue(Instance, 0, Color.R);
	Body->SetCustomDataValue(Instance, 1, Color.G);
	Body->SetCustomDataValue(Instance, 2, Color.B);
}

void ATrafficSystem::UpdateCars(float DeltaTime)
{
	const TArray<FTrafficCar>& Cars = Simulation.GetCars();
	for (int32 Index = 0; Index < Cars.Num(); ++Index)
	{
		const FTrafficCar& Car = Cars[Index];
		const FTrafficModel& Model = Models[Car.Type];
		const int32 Slot = Slots[Index];
		const FTransform Pose = Car.IsActive() ? CarPose(Car) : Hidden;
		Spin[Index] = FMath::Fmod(Spin[Index] + Car.Speed * DeltaTime / Model.WheelRadius, UE_TWO_PI);
		// Un coche recién colocado no debe dejar estela desde donde estaba.
		const bool bFresh = PaintedSerial[Index] != Car.Serial;
		Bodies[Car.Type]->UpdateInstanceTransform(Slot, Pose, true, false, bFresh);
		for (int32 Corner = 0; Corner < 4; ++Corner)
		{
			Wheels[Car.Type]->UpdateInstanceTransform(Slot * 4 + Corner, Car.IsActive() ? WheelPlace(Model, Corner, Spin[Index]) * Pose : Hidden, true, false, bFresh);
		}
		if (bFresh)
		{
			PaintCar(Index, Bodies[Car.Type], Slot);
			PaintedSerial[Index] = Car.Serial;
		}
		Bodies[Car.Type]->SetCustomDataValue(Slot, 3, Car.Acceleration < -80.0f || Car.Speed < 30.0f ? 1.0f : 0.0f);
	}
	for (int32 Model = 0; Model < Models.Num(); ++Model)
	{
		Bodies[Model]->MarkRenderStateDirty();
		Wheels[Model]->MarkRenderStateDirty();
	}
}

void ATrafficSystem::UpdateBlockers(const APawn* Player)
{
	if (!Player)
	{
		return;
	}
	const TArray<FTrafficCar>& Cars = Simulation.GetCars();
	TArray<TPair<double, int32>> Near;
	for (int32 Index = 0; Index < Cars.Num(); ++Index)
	{
		const double Away = Cars[Index].IsActive() ? FVector::Dist2D(Simulation.PointBehind(Cars[Index], 0.0f), Player->GetActorLocation()) : BlockerReachCm;
		if (Away < BlockerReachCm)
		{
			Near.Emplace(Away, Index);
		}
	}
	Near.Sort([](const TPair<double, int32>& A, const TPair<double, int32>& B) { return A.Key < B.Key; });
	Near.SetNum(FMath::Min(Near.Num(), Blockers.Num()));
	// Cada caja sigue a su coche mientras esté entre los cercanos.
	for (FTrafficBlocker& Blocker : Blockers)
	{
		const int32 Found = Near.IndexOfByPredicate([&](const TPair<double, int32>& Item) { return Item.Value == Blocker.Car && Cars[Item.Value].Serial == Blocker.Serial; });
		if (Found == INDEX_NONE)
		{
			Blocker.Car = INDEX_NONE;
			Blocker.Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
		else
		{
			Near.RemoveAt(Found);
		}
	}
	for (FTrafficBlocker& Blocker : Blockers)
	{
		const bool bNew = Blocker.Car == INDEX_NONE && !Near.IsEmpty();
		if (bNew)
		{
			Blocker.Car = Near.Pop().Value;
			Blocker.Serial = Cars[Blocker.Car].Serial;
		}
		if (Blocker.Car == INDEX_NONE)
		{
			continue;
		}
		const FTrafficModel& Model = Models[Cars[Blocker.Car].Type];
		const FTransform Pose = CarPose(Cars[Blocker.Car]);
		const FVector Center((Model.WheelBase - Model.Length) * 0.5 + Model.FrontOverhang, 0.0, (Model.Height + 20.0) * 0.5);
		Blocker.Box->SetBoxExtent(FVector(Model.Length * 0.5, Model.Width * 0.5, (Model.Height - 20.0) * 0.5), bNew);
		Blocker.Box->SetWorldLocationAndRotation(Pose.TransformPosition(Center), Pose.GetRotation(), false, nullptr, bNew ? ETeleportType::TeleportPhysics : ETeleportType::None);
		if (bNew)
		{
			Blocker.Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		}
	}
}

void ATrafficSystem::CheckImpacts(const APawn* Player)
{
	if (!Player)
	{
		return;
	}
	const FVector Velocity = Player->GetVelocity();
	const TArray<FTrafficCar>& Cars = Simulation.GetCars();
	for (int32 Index = 0; Index < Cars.Num(); ++Index)
	{
		if (!Cars[Index].IsActive() || FVector::Dist2D(Simulation.PointBehind(Cars[Index], 0.0f), Player->GetActorLocation()) > 2000.0)
		{
			continue;
		}
		const FTrafficModel& Model = Models[Cars[Index].Type];
		const FTransform Pose = CarPose(Cars[Index]);
		const FVector Forward = Pose.GetUnitAxis(EAxis::X);
		const FVector Own = Forward * Cars[Index].Speed;
		if ((Velocity - Own).Size2D() < ImpactSpeed)
		{
			continue;
		}
		const FVector Center = Pose.GetLocation() + Forward * ((Model.WheelBase - Model.Length) * 0.5 + Model.FrontOverhang);
		// Se mira un poco por delante: la física tiene que tener el coche antes de que llegue el golpe.
		for (const float Ahead : {0.0f, 0.03f, 0.06f})
		{
			const TrafficMath::FFlatBox Mine{FVector2D(Player->GetActorLocation() + Velocity * Ahead), FVector2D(Player->GetActorForwardVector()).GetSafeNormal(), FVector2D(PlayerHalfLength, PlayerHalfWidth)};
			const TrafficMath::FFlatBox Theirs{FVector2D(Center + Own * Ahead), FVector2D(Forward).GetSafeNormal(), FVector2D(Model.Length * 0.5, Model.Width * 0.5)};
			if (TrafficMath::Overlap(Mine, Theirs))
			{
				Wreck(Index, Pose);
				break;
			}
		}
	}
}

void ATrafficSystem::Wreck(int32 CarIndex, const FTransform& Pose)
{
	const FTrafficCar Car = Simulation.GetCars()[CarIndex];
	const FTrafficModel& Model = Models[Car.Type];
	// Si no queda ninguno libre se reaprovecha el más antiguo.
	FTrafficWreck* Target = Algo::MaxElementBy(Wreckage, [](const FTrafficWreck& Item) { return Item.bActive ? Item.Age : 1.0e9f; });
	for (FTrafficBlocker& Blocker : Blockers)
	{
		if (Blocker.Car == CarIndex)
		{
			Blocker.Car = INDEX_NONE;
			Blocker.Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		}
	}
	const float Half = (Model.Height - 8.0f) * 0.5f;
	const double Offset = (Model.WheelBase - Model.Length) * 0.5 + Model.FrontOverhang;
	Target->Box->SetSimulatePhysics(false);
	Target->Box->SetBoxExtent(FVector(Model.Length * 0.5, Model.Width * 0.5, Half));
	Target->Box->SetWorldTransform(FTransform(Pose.GetRotation(), Pose.TransformPosition(FVector(Offset, 0.0, Half + 8.0))), false, nullptr, ETeleportType::TeleportPhysics);
	const FTransform Inside(FVector(-Offset, 0.0, -(Half + 8.0)));
	Target->Body->SetStaticMesh(Model.Body);
	Target->Body->UpdateInstanceTransform(0, Inside, false, true, true);
	Target->Wheels->SetStaticMesh(Model.Wheel);
	for (int32 Corner = 0; Corner < 4; ++Corner)
	{
		Target->Wheels->UpdateInstanceTransform(Corner, WheelPlace(Model, Corner, Spin[CarIndex]) * Inside, false, true, true);
	}
	PaintCar(CarIndex, Target->Body, 0);
	Target->Box->SetVisibility(true, true);
	Target->Box->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
	Target->Box->SetMassOverrideInKg(NAME_None, Model.bLarge ? 11000.0f : 1350.0f);
	Target->Box->SetCenterOfMass(FVector(0.0, 0.0, -Half * 0.5));
	Target->Box->SetSimulatePhysics(true);
	Target->Box->SetPhysicsLinearVelocity(Pose.GetUnitAxis(EAxis::X) * Car.Speed);
	Target->Model = Car.Type;
	Target->Age = 0.0f;
	Target->bActive = true;
	Simulation.Remove(CarIndex);
	++Wrecked;
}

void ATrafficSystem::UpdateWrecks(const APawn* Player, float DeltaTime)
{
	for (FTrafficWreck& Wreck : Wreckage)
	{
		if (!Wreck.bActive)
		{
			continue;
		}
		Wreck.Age += DeltaTime;
		const FVector Spot = Wreck.Box->GetComponentLocation();
		const bool bFar = Player && FVector::Dist2D(Spot, Player->GetActorLocation()) > NearCm * 1.5f;
		// Se retira sin que se vea, para que no corte la calle para siempre.
		if ((bFar || Wreck.Age > 45.0f) && !IsSeen(Spot))
		{
			Wreck.bActive = false;
			Wreck.Box->SetSimulatePhysics(false);
			Wreck.Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Wreck.Box->SetVisibility(false, true);
		}
	}
}

void ATrafficSystem::UpdateSignals()
{
	bool bChanged = false;
	for (int32 Index = 0; Index < Network.Heads.Num() && !Lenses.IsEmpty(); ++Index)
	{
		const FSignalHead& Head = Network.Heads[Index];
		const ESignal State = TrafficMath::Signal(Head.Controller, Network.Controllers[Head.Controller], Head.Phase, Simulation.GetTime());
		const bool bLit = static_cast<int32>(State) == Head.Color;
		if (bLit != LensLit[Index])
		{
			LensLit[Index] = bLit;
			Lenses[Head.Color]->UpdateInstanceTransform(LensSlots[Index], bLit ? Head.Transform : Hidden, true, false, true);
			bChanged = true;
		}
	}
	for (UInstancedStaticMeshComponent* Lens : Lenses)
	{
		if (bChanged)
		{
			Lens->MarkRenderStateDirty();
		}
	}
}

void ATrafficSystem::UpdateSound(const APawn* Player)
{
	if (!Player)
	{
		return;
	}
	TArray<TPair<double, FHeardCar>> Close;
	const bool bMayHonk = Simulation.GetTime() >= NextHorn;
	for (const FTrafficCar& Car : Simulation.GetCars())
	{
		if (!Car.IsActive())
		{
			continue;
		}
		const FVector Spot = Simulation.PointBehind(Car, 0.0f);
		const double Away = FVector::Dist2D(Spot, Player->GetActorLocation());
		if (Away >= BlockerReachCm)
		{
			continue;
		}
		Close.Emplace(Away, FHeardCar{Spot, Car.Speed});
		if (bMayHonk && Car.Blocked > 4.0f && Simulation.GetTime() >= NextHorn)
		{
			Audio->Honk(Spot);
			NextHorn = Simulation.GetTime() + 6.0;
		}
	}
	Close.Sort([](const TPair<double, FHeardCar>& A, const TPair<double, FHeardCar>& B) { return A.Key < B.Key; });
	TArray<FHeardCar> Heard;
	for (int32 Index = 0; Index < FMath::Min(Close.Num(), UCityAudioComponent::Voices); ++Index)
	{
		Heard.Add(Close[Index].Value);
	}
	Audio->Update(Heard);
}

void ATrafficSystem::Report()
{
	if (Simulation.GetTime() < NextReport)
	{
		return;
	}
	NextReport += 60.0;
	int32 Active = 0;
	for (const FTrafficCar& Car : Simulation.GetCars())
	{
		Active += Car.IsActive() ? 1 : 0;
	}
	const FPedestrianSimulation& People = Crowd->GetSimulation();
	UE_LOG(LogSevillaDrive, Display, TEXT("Peatones a los %.0f s: %d han cruzado, %d se han apartado, %d empujados"), Simulation.GetTime(), People.GetCrossed(), People.GetDodges(), People.GetPushes());
	UE_LOG(LogSevillaDrive, Display, TEXT("Tráfico a los %.0f s: %d coches, espera máxima %.0f s, %d rojos saltados, %d solapes, %d han salido, %d golpeados"),
		Simulation.GetTime(), Active, Simulation.GetLongestWait(), Simulation.GetRedLightsRun(), Simulation.GetOverlaps(), Simulation.GetFinished(), Wrecked);
}
