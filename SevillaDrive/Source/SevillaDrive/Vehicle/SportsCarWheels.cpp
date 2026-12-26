#include "Vehicle/SportsCarWheels.h"
#include "Vehicle/SportsCarConfig.h"

USportsCarWheel::USportsCarWheel(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	bAffectedByBrake = true;
	bABSEnabled = true;
	bTractionControlEnabled = true;
	WheelLoadRatio = 1.0f;
	SweepShape = ESweepShape::Raycast;
}

void USportsCarWheel::ApplyAxle(const FSportsCarAxle& Axle)
{
	WheelRadius = Axle.WheelRadius;
	WheelWidth = Axle.WheelWidth;
	WheelMass = Axle.WheelMass;
	FrictionForceMultiplier = Axle.Grip;
	CorneringStiffness = Axle.CorneringStiffness;
	SideSlipModifier = Axle.SideSlipModifier;
	SpringRate = Axle.SpringRate;
	SpringPreload = Axle.SpringPreload;
	SuspensionDampingRatio = Axle.DampingRatio;
	RollbarScaling = Axle.RollbarScaling;
	SuspensionMaxRaise = Axle.MaxRaise;
	SuspensionMaxDrop = Axle.MaxDrop;
	MaxBrakeTorque = Axle.BrakeTorque;
	MaxHandBrakeTorque = Axle.HandbrakeTorque;
}

USportsCarFrontWheel::USportsCarFrontWheel(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	AxleType = EAxleType::Front;
	bAffectedBySteering = true;
	bAffectedByHandbrake = false;
	bAffectedByEngine = false;
}

USportsCarRearWheel::USportsCarRearWheel(const FObjectInitializer& ObjectInitializer)
	: Super(ObjectInitializer)
{
	AxleType = EAxleType::Rear;
	bAffectedBySteering = false;
	bAffectedByHandbrake = true;
	bAffectedByEngine = true;
	MaxSteerAngle = 0.0f;
}
