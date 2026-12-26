#include "Telemetry/DrivingScenarios.h"
#include "SevillaDrive.h"
#include "Core/CircuitRoute.h"
#include "Telemetry/AccelerationTimer.h"
#include "Vehicle/SportsCarMovementComponent.h"
#include "Vehicle/SportsCarPawn.h"
#include "EngineUtils.h"

namespace
{
	constexpr float KmhToMs = 1.0f / 3.6f;
	constexpr float StoppedKmh = 0.5f;

	/** Mantiene una velocidad con gas y freno proporcionales. */
	void HoldSpeed(ASportsCarPawn& Car, float SpeedKmh, float TargetKmh)
	{
		const float Error = TargetKmh - SpeedKmh;
		const float DragThrottle = 0.1f + 0.65f * FMath::Square(TargetKmh / 200.0f);
		Car.SetThrottle(FMath::Clamp(DragThrottle + Error * 0.12f, 0.0f, 1.0f));
		Car.SetBrake(Error < -5.0f ? FMath::Clamp(-Error * 0.04f, 0.0f, 1.0f) : 0.0f);
	}

	/** Dirección (-1..1) para apuntar a un punto del suelo, como haría una persona mirando lejos. */
	float SteerTowards(const FDrivingSample& Sample, const FVector2D& TargetM, float Gain)
	{
		const FVector2D ToTarget = TargetM - Sample.PositionM;
		const float TargetYaw = FMath::RadiansToDegrees(static_cast<float>(FMath::Atan2(ToTarget.Y, ToTarget.X)));
		const float CourseYaw = Sample.YawDeg + Sample.SlipAngleDeg;
		return FMath::Clamp(FMath::FindDeltaAngleDegrees(CourseYaw, TargetYaw) * Gain, -1.0f, 1.0f);
	}

	class FLaunchScenario : public IDrivingScenario
	{
	public:
		virtual bool Drive(ASportsCarPawn& Car, const FDrivingSample& Sample) override
		{
			bBraking |= Sample.SpeedKmh > 105.0f;
			Car.SetThrottle(bBraking ? 0.0f : 1.0f);
			Car.SetBrake(bBraking ? 1.0f : 0.0f);
			Timer.Update(Sample.Time, Sample.SpeedKmh, Sample.DistanceM, bBraking);
			return bBraking && Sample.SpeedKmh < StoppedKmh;
		}

		virtual void Report(TMap<FString, double>& OutMetrics) const override
		{
			OutMetrics.Add(TEXT("cero_a_cien_s"), Timer.GetZeroToHundredSeconds().Get(-1.0f));
			OutMetrics.Add(TEXT("cien_a_cero_m"), Timer.GetBrakingDistanceM().Get(-1.0f));
		}

	private:
		FAccelerationTimer Timer;
		bool bBraking = false;
	};

	class FStraightScenario : public IDrivingScenario
	{
	public:
		virtual bool Drive(ASportsCarPawn& Car, const FDrivingSample& Sample) override
		{
			constexpr float TargetKmh = 200.0f;
			constexpr double MeasuredM = 200.0;
			Car.SetSteering(0.0f);
			HoldSpeed(Car, Sample.SpeedKmh, TargetKmh);
			if (!Start.IsSet() && Sample.SpeedKmh >= TargetKmh - 1.0f)
			{
				Start = Sample;
			}
			if (!Start.IsSet())
			{
				return false;
			}
			const FVector2D Moved = Sample.PositionM - Start->PositionM;
			MaxDriftM = FMath::Max(MaxDriftM, FMath::Abs(Moved.Y));
			MinSpeedKmh = FMath::Min(MinSpeedKmh, Sample.SpeedKmh);
			return Moved.Size() >= MeasuredM;
		}

		virtual void Report(TMap<FString, double>& OutMetrics) const override
		{
			OutMetrics.Add(TEXT("desvio_max_m"), MaxDriftM);
			OutMetrics.Add(TEXT("velocidad_min_kmh"), MinSpeedKmh);
			OutMetrics.Add(TEXT("desvio_desde_salida_m"), Start.IsSet() ? FMath::Abs(Start->PositionM.Y) : -1.0);
		}

	private:
		TOptional<FDrivingSample> Start;
		double MaxDriftM = 0.0;
		float MinSpeedKmh = TNumericLimits<float>::Max();
	};

	class FTopSpeedScenario : public IDrivingScenario
	{
	public:
		virtual bool Drive(ASportsCarPawn& Car, const FDrivingSample& Sample) override
		{
			constexpr double MaxSeconds = 60.0;
			constexpr double TrackLengthM = 5000.0;
			Car.SetThrottle(1.0f);
			if (!StartTime.IsSet())
			{
				StartTime = Sample.Time;
			}
			if (ZeroToTwoHundred < 0.0 && Sample.SpeedKmh >= 200.0f)
			{
				ZeroToTwoHundred = Sample.Time - StartTime.GetValue();
			}
			MaxSpeedKmh = FMath::Max(MaxSpeedKmh, Sample.SpeedKmh);
			return Sample.Time - StartTime.GetValue() > MaxSeconds || Sample.DistanceM > TrackLengthM;
		}

		virtual void Report(TMap<FString, double>& OutMetrics) const override
		{
			OutMetrics.Add(TEXT("velocidad_max_kmh"), MaxSpeedKmh);
			OutMetrics.Add(TEXT("cero_a_doscientos_s"), ZeroToTwoHundred);
		}

	private:
		TOptional<double> StartTime;
		double ZeroToTwoHundred = -1.0;
		float MaxSpeedKmh = 0.0f;
	};

	class FSlalomScenario : public IDrivingScenario
	{
	public:
		virtual bool Drive(ASportsCarPawn& Car, const FDrivingSample& Sample) override
		{
			constexpr float TargetKmh = 80.0f;
			constexpr double ConeSpacingM = 24.0;
			// Con 1,3 m la trazada pide 1,1 g, cerca del límite del coche.
			constexpr double AmplitudeM = 1.3;
			constexpr double LookAheadM = 14.0;
			constexpr float SteeringGain = 0.08f;
			constexpr double LengthM = 10.0 * ConeSpacingM;
			HoldSpeed(Car, Sample.SpeedKmh, TargetKmh);
			if (!StartX.IsSet() && Sample.SpeedKmh >= TargetKmh - 2.0f)
			{
				StartX = Sample.PositionM.X;
			}
			if (!StartX.IsSet())
			{
				return false;
			}
			const auto PathY = [this](double X)
			{
				// La amplitud crece en los dos primeros conos para entrar sin un giro brusco.
				const double Along = FMath::Max(X - StartX.GetValue(), 0.0);
				return AmplitudeM * FMath::Min(Along / (2.0 * ConeSpacingM), 1.0) * FMath::Sin(UE_DOUBLE_PI * Along / ConeSpacingM);
			};
			const double TargetX = Sample.PositionM.X + LookAheadM;
			Car.SetSteering(SteerTowards(Sample, FVector2D(TargetX, PathY(TargetX)), SteeringGain));
			MaxRollDeg = FMath::Max(MaxRollDeg, FMath::Abs(Sample.RollDeg));
			MaxSlipDeg = FMath::Max(MaxSlipDeg, FMath::Abs(Sample.SlipAngleDeg));
			MaxPathErrorM = FMath::Max(MaxPathErrorM, FMath::Abs(Sample.PositionM.Y - PathY(Sample.PositionM.X)));
			MinWheels = FMath::Min(MinWheels, Sample.WheelsOnGround);
			MinSpeedKmh = FMath::Min(MinSpeedKmh, Sample.SpeedKmh);
			return Sample.PositionM.X - StartX.GetValue() > LengthM;
		}

		virtual void Report(TMap<FString, double>& OutMetrics) const override
		{
			OutMetrics.Add(TEXT("balanceo_max_grados"), MaxRollDeg);
			OutMetrics.Add(TEXT("deriva_max_grados"), MaxSlipDeg);
			OutMetrics.Add(TEXT("error_trazada_max_m"), MaxPathErrorM);
			OutMetrics.Add(TEXT("ruedas_en_suelo_min"), MinWheels);
			OutMetrics.Add(TEXT("velocidad_min_kmh"), MinSpeedKmh);
		}

	private:
		TOptional<double> StartX;
		double MaxPathErrorM = 0.0;
		float MaxRollDeg = 0.0f;
		float MaxSlipDeg = 0.0f;
		float MinSpeedKmh = TNumericLimits<float>::Max();
		int32 MinWheels = 4;
	};

	/** Gas a fondo en curva. Si el coche se cruza, contravolante para recuperarlo. */
	class FSlideScenario : public IDrivingScenario
	{
	public:
		explicit FSlideScenario(bool bInTractionControl)
			: bTractionControl(bInTractionControl)
		{
		}

		virtual bool Drive(ASportsCarPawn& Car, const FDrivingSample& Sample) override
		{
			const float SlipDeg = FMath::Abs(Sample.SlipAngleDeg);
			MaxSlipDeg = FMath::Max(MaxSlipDeg, SlipDeg);
			switch (Phase)
			{
			case EPhase::Approach:
				Car.GetSportsCarMovement()->SetTractionControl(bTractionControl);
				HoldSpeed(Car, Sample.SpeedKmh, 60.0f);
				Car.SetSteering(Sample.SpeedKmh > 55.0f ? 0.5f : 0.0f);
				Advance(Sample.SpeedKmh > 55.0f, 2.0, Sample.Time, EPhase::Provoke);
				return false;
			case EPhase::Provoke:
				Car.SetThrottle(1.0f);
				Car.SetSteering(0.6f);
				if (SlipDeg > 18.0f)
				{
					bProvoked = true;
				}
				Advance(bProvoked, 0.0, Sample.Time, EPhase::Recover);
				return Sample.Time - PhaseStart > 6.0 && !bProvoked;
			default:
				Car.SetThrottle(0.15f);
				Car.SetSteering(FMath::Clamp(Sample.SlipAngleDeg * 0.05f, -1.0f, 1.0f));
				if (RecoverySeconds < 0.0 && SlipDeg < 3.0f)
				{
					RecoverySeconds = Sample.Time - PhaseStart;
				}
				return Sample.Time - PhaseStart > 5.0;
			}
		}

		virtual void Report(TMap<FString, double>& OutMetrics) const override
		{
			OutMetrics.Add(TEXT("se_cruza"), bProvoked ? 1.0 : 0.0);
			OutMetrics.Add(TEXT("deriva_max_grados"), MaxSlipDeg);
			OutMetrics.Add(TEXT("recuperacion_s"), RecoverySeconds);
		}

	private:
		enum class EPhase : uint8
		{
			Approach,
			Provoke,
			Recover
		};

		void Advance(bool bCondition, double HoldSeconds, double Time, EPhase Next)
		{
			if (!bCondition)
			{
				return;
			}
			if (!ConditionStart.IsSet())
			{
				ConditionStart = Time;
			}
			if (Time - ConditionStart.GetValue() >= HoldSeconds)
			{
				Phase = Next;
				PhaseStart = Time;
				ConditionStart.Reset();
			}
		}

		EPhase Phase = EPhase::Approach;
		TOptional<double> ConditionStart;
		double PhaseStart = 0.0;
		double RecoverySeconds = -1.0;
		float MaxSlipDeg = 0.0f;
		bool bProvoked = false;
		bool bTractionControl;
	};

	/** Óvalo con rectas a fondo y frenadas, durante el tiempo pedido. Para fps y estabilidad. */
	class FCruiseScenario : public IDrivingScenario
	{
	public:
		explicit FCruiseScenario(float InDuration)
			: Duration(InDuration)
		{
		}

		virtual bool Drive(ASportsCarPawn& Car, const FDrivingSample& Sample) override
		{
			if (!StartTime.IsSet())
			{
				StartTime = Sample.Time;
				Origin = Sample.PositionM;
			}
			const FVector2D Local = Sample.PositionM - Origin;
			const bool bOnStraight = Local.X > 0.0 && Local.X < StraightM;
			const bool bOutbound = Local.Y < RadiusM;
			const double ToCorner = bOutbound ? StraightM - Local.X : Local.X;
			const float CornerMs = CornerKmh * KmhToMs;
			const float SafeMs = FMath::Sqrt(CornerMs * CornerMs + 2.0f * BrakingMs2 * static_cast<float>(FMath::Max(ToCorner, 0.0)));
			HoldSpeed(Car, Sample.SpeedKmh, bOnStraight ? FMath::Min(SafeMs / KmhToMs, TopKmh) : CornerKmh);
			Car.SetSteering(SteerTowards(Sample, Origin + LookAhead(Local, FMath::Max(17.0, 0.4 * Sample.SpeedKmh)), 0.09f * CornerKmh / FMath::Max(Sample.SpeedKmh, CornerKmh)));

			MinHeightM = FMath::Min(MinHeightM, Sample.HeightM);
			MaxRollDeg = FMath::Max(MaxRollDeg, FMath::Abs(Sample.RollDeg));
			FinalDistanceM = Sample.DistanceM;
			return Sample.Time - StartTime.GetValue() > Duration;
		}

		virtual void Report(TMap<FString, double>& OutMetrics) const override
		{
			OutMetrics.Add(TEXT("distancia_km"), FinalDistanceM / 1000.0);
			OutMetrics.Add(TEXT("altura_min_m"), MinHeightM);
			OutMetrics.Add(TEXT("balanceo_max_grados"), MaxRollDeg);
		}

	private:
		FVector2D LookAhead(const FVector2D& Local, double Ahead) const
		{
			if (Local.X >= StraightM || (Local.X > StraightM - Ahead && Local.Y < RadiusM))
			{
				return ArcPoint(FVector2D(StraightM, RadiusM), Local, Ahead);
			}
			if (Local.X <= 0.0 || (Local.X < Ahead && Local.Y >= RadiusM))
			{
				return ArcPoint(FVector2D(0.0, RadiusM), Local, Ahead);
			}
			return Local.Y < RadiusM ? FVector2D(Local.X + Ahead, 0.0) : FVector2D(Local.X - Ahead, 2.0 * RadiusM);
		}

		FVector2D ArcPoint(const FVector2D& Center, const FVector2D& Local, double Ahead) const
		{
			const FVector2D Radial = Local - Center;
			const double Angle = FMath::Atan2(Radial.Y, Radial.X) + Ahead / RadiusM;
			return Center + RadiusM * FVector2D(FMath::Cos(Angle), FMath::Sin(Angle));
		}

		static constexpr double StraightM = 900.0;
		static constexpr double RadiusM = 60.0;
		static constexpr float CornerKmh = 75.0f;
		static constexpr float TopKmh = 230.0f;
		static constexpr float BrakingMs2 = 7.0f;

		TOptional<double> StartTime;
		FVector2D Origin = FVector2D::ZeroVector;
		double FinalDistanceM = 0.0;
		float Duration;
		float MinHeightM = TNumericLimits<float>::Max();
		float MaxRollDeg = 0.0f;
	};

	/** Una vuelta al circuito de Sevilla por el eje de la calzada, a 60 km/h donde las curvas lo permiten. */
	class FLapScenario final : public IDrivingScenario
	{
	public:
		virtual bool Drive(ASportsCarPawn& Car, const FDrivingSample& Sample) override
		{
			if (Points.IsEmpty() && !LoadRoute(Car))
			{
				return true;
			}
			const double DeltaTime = LastTime.IsSet() ? Sample.Time - LastTime.GetValue() : 0.0;
			LastTime = Sample.Time;
			Index = CircuitMath::Advance(Points, Index, Sample.PositionM);

			const double LookAheadM = FMath::Max(MinLookAheadM, Sample.SpeedKmh * KmhToMs * LookAheadSeconds);
			Car.SetSteering(SteerTowards(Sample, CircuitMath::PointAhead(Points, Index, LookAheadM), SteeringGain));
			HoldSpeed(Car, Sample.SpeedKmh, CircuitMath::SafeSpeedKmh(Points, Index, TopKmh));

			MaxSpeedKmh = FMath::Max(MaxSpeedKmh, Sample.SpeedKmh);
			MaxDeviationM = FMath::Max(MaxDeviationM, CircuitMath::DistanceToRoute(Points, Index, Sample.PositionM));
			MinWheels = FMath::Min(MinWheels, Sample.WheelsOnGround);
			LiftedSeconds += Sample.WheelsOnGround < NumWheels ? DeltaTime : 0.0;
			MaxRollDeg = FMath::Max(MaxRollDeg, FMath::Abs(Sample.RollDeg));
			DistanceM = Sample.DistanceM;
			return Index >= Points.Num();
		}

		virtual void Report(TMap<FString, double>& OutMetrics) const override
		{
			OutMetrics.Add(TEXT("vuelta_pct"), Points.IsEmpty() ? 0.0 : 100.0 * Index / Points.Num());
			OutMetrics.Add(TEXT("distancia_km"), DistanceM / 1000.0);
			OutMetrics.Add(TEXT("velocidad_max_kmh"), MaxSpeedKmh);
			OutMetrics.Add(TEXT("desvio_max_m"), MaxDeviationM);
			OutMetrics.Add(TEXT("ruedas_min"), MinWheels);
			OutMetrics.Add(TEXT("segundos_sin_4_ruedas"), LiftedSeconds);
			OutMetrics.Add(TEXT("balanceo_max_grados"), MaxRollDeg);
		}

	private:
		bool LoadRoute(const ASportsCarPawn& Car)
		{
			for (TActorIterator<ACircuitRoute> Route(Car.GetWorld()); Route; ++Route)
			{
				for (const FVector& Point : Route->Points)
				{
					Points.Add(FVector2D(Point) * CmToM);
				}
			}
			if (Points.IsEmpty())
			{
				UE_LOG(LogSevillaDrive, Error, TEXT("La prueba lap necesita el mapa Sevilla: aquí no hay circuito."));
			}
			return !Points.IsEmpty();
		}

		static constexpr double CmToM = 0.01;
		static constexpr double MinLookAheadM = 5.0;
		static constexpr double LookAheadSeconds = 0.6;
		static constexpr float SteeringGain = 0.05f;
		static constexpr float TopKmh = 62.0f;
		static constexpr int32 NumWheels = 4;

		TArray<FVector2D> Points;
		TOptional<double> LastTime;
		int32 Index = 0;
		int32 MinWheels = NumWheels;
		double DistanceM = 0.0;
		double MaxDeviationM = 0.0;
		double LiftedSeconds = 0.0;
		float MaxSpeedKmh = 0.0f;
		float MaxRollDeg = 0.0f;
	};
}

TUniquePtr<IDrivingScenario> MakeDrivingScenario(const FString& Name, float DurationSeconds)
{
	if (Name == TEXT("launch"))
	{
		return MakeUnique<FLaunchScenario>();
	}
	if (Name == TEXT("straight"))
	{
		return MakeUnique<FStraightScenario>();
	}
	if (Name == TEXT("topspeed"))
	{
		return MakeUnique<FTopSpeedScenario>();
	}
	if (Name == TEXT("slalom"))
	{
		return MakeUnique<FSlalomScenario>();
	}
	if (Name == TEXT("slide"))
	{
		return MakeUnique<FSlideScenario>(false);
	}
	if (Name == TEXT("traction"))
	{
		return MakeUnique<FSlideScenario>(true);
	}
	if (Name == TEXT("cruise"))
	{
		return MakeUnique<FCruiseScenario>(DurationSeconds);
	}
	if (Name == TEXT("lap"))
	{
		return MakeUnique<FLapScenario>();
	}
	return nullptr;
}
