#include "Telemetry/DrivingHUD.h"
#include "Core/CircuitRoute.h"
#include "Core/Credits.h"
#include "Vehicle/SportsCarMovementComponent.h"
#include "Vehicle/SportsCarPawn.h"
#include "Engine/Canvas.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"

namespace
{
	constexpr float CmsToKmh = 0.036f;
	constexpr float CmToM = 0.01f;
	constexpr float ReferenceHeight = 1080.0f;
	constexpr float FrameSmoothing = 0.05f;
	constexpr float BrakingThreshold = 0.05f;
	constexpr float RedLineFraction = 0.93f;

	const FLinearColor PanelColor(0.0f, 0.0f, 0.0f, 0.55f);
	const FLinearColor TextColor(0.95f, 0.95f, 0.95f);
	const FLinearColor DimColor(0.65f, 0.65f, 0.65f);
	const FLinearColor ThrottleColor(0.2f, 0.8f, 0.3f);
	const FLinearColor BrakeColor(0.9f, 0.2f, 0.15f);
	const FLinearColor RevColor(0.95f, 0.75f, 0.2f);

	const TCHAR* WingText(VehicleMath::EWingMode Mode)
	{
		switch (Mode)
		{
		case VehicleMath::EWingMode::LowDrag:
			return TEXT("baja resistencia");
		case VehicleMath::EWingMode::AirBrake:
			return TEXT("freno");
		default:
			return TEXT("apoyo");
		}
	}

	FString GearText(int32 Gear)
	{
		return Gear < 0 ? TEXT("R") : (Gear == 0 ? TEXT("N") : FString::FromInt(Gear));
	}

	FString OptionalText(const TOptional<float>& Value, const TCHAR* Unit)
	{
		return Value.IsSet() ? FString::Printf(TEXT("%.2f %s"), Value.GetValue(), Unit) : FString(TEXT("--"));
	}
}

void ADrivingHUD::BeginPlay()
{
	Super::BeginPlay();

	bUsesMapData = static_cast<bool>(TActorIterator<ACircuitRoute>(GetWorld()));
	EnableInput(GetOwningPlayerController());
	if (InputComponent)
	{
		InputComponent->BindKey(EKeys::H, IE_Pressed, this, &ADrivingHUD::ToggleCredits);
		InputComponent->BindKey(EKeys::Gamepad_Special_Left, IE_Pressed, this, &ADrivingHUD::ToggleCredits);
	}
}

void ADrivingHUD::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	SmoothedFrameMs = FMath::Lerp(SmoothedFrameMs, DeltaSeconds * 1000.0f, FrameSmoothing);
	const ASportsCarPawn* Car = Cast<ASportsCarPawn>(GetOwningPawn());
	if (!Car)
	{
		return;
	}

	USportsCarMovementComponent* Movement = Car->GetSportsCarMovement();
	const float SpeedCms = FMath::Abs(Movement->GetForwardSpeed());
	DistanceM += SpeedCms * CmToM * DeltaSeconds;
	Timer.Update(GetWorld()->GetTimeSeconds(), SpeedCms * CmsToKmh, DistanceM, Movement->GetBrakeInput() > BrakingThreshold);
}

void ADrivingHUD::DrawHUD()
{
	Super::DrawHUD();

	if (!Canvas)
	{
		return;
	}
	const float Scale = Canvas->SizeY / ReferenceHeight;
	if (bShowCredits)
	{
		DrawCredits(Scale);
		return;
	}
	if (bUsesMapData)
	{
		DrawNotice(Scale);
	}

	ASportsCarPawn* Car = Cast<ASportsCarPawn>(GetOwningPawn());
	if (!Car)
	{
		return;
	}
	DrawSpeedPanel(*Car, Scale);
	DrawPedals(*Car, Scale);
	DrawTimes(*Car, Scale);
}

void ADrivingHUD::DrawSpeedPanel(const ASportsCarPawn& Car, float Scale)
{
	const USportsCarMovementComponent* Movement = Car.GetSportsCarMovement();
	const float X = Canvas->SizeX - 380.0f * Scale;
	const float Y = Canvas->SizeY - 220.0f * Scale;
	DrawRect(PanelColor, X, Y, 350.0f * Scale, 190.0f * Scale);

	UFont* Large = GEngine->GetLargeFont();
	UFont* Medium = GEngine->GetMediumFont();
	const float SpeedKmh = FMath::Abs(Movement->GetForwardSpeed()) * CmsToKmh;
	DrawText(FString::Printf(TEXT("%3.0f km/h"), SpeedKmh), TextColor, X + 20.0f * Scale, Y + 14.0f * Scale, Large, 2.2f * Scale);
	DrawText(GearText(Movement->GetCurrentGear()), RevColor, X + 290.0f * Scale, Y + 14.0f * Scale, Large, 2.6f * Scale);

	const float RevFraction = Movement->GetEngineRotationSpeed() / FMath::Max(Movement->GetConfig().MaxRPM, 1.0f);
	DrawBar(X + 20.0f * Scale, Y + 88.0f * Scale, 310.0f * Scale, 16.0f * Scale, RevFraction, RevFraction > RedLineFraction ? BrakeColor : RevColor);
	DrawText(FString::Printf(TEXT("%.0f rpm"), Movement->GetEngineRotationSpeed()), DimColor, X + 20.0f * Scale, Y + 110.0f * Scale, Medium, 1.2f * Scale);
	DrawText(FString::Printf(TEXT("Cambio: %s   Tracción: %s"), Movement->IsGearboxAutomatic() ? TEXT("auto") : TEXT("manual"), Movement->IsTractionControlOn() ? TEXT("sí") : TEXT("no")),
		DimColor, X + 20.0f * Scale, Y + 134.0f * Scale, Medium, 1.2f * Scale);
	DrawText(FString::Printf(TEXT("Alerón: %s"), WingText(Movement->GetWingMode())), DimColor, X + 20.0f * Scale, Y + 158.0f * Scale, Medium, 1.2f * Scale);
}

void ADrivingHUD::DrawPedals(ASportsCarPawn& Car, float Scale)
{
	USportsCarMovementComponent* Movement = Car.GetSportsCarMovement();
	const float X = Canvas->SizeX - 380.0f * Scale;
	const float Y = Canvas->SizeY - 262.0f * Scale;
	const float Width = 110.0f * Scale;
	const float Height = 14.0f * Scale;
	DrawRect(PanelColor, X, Y - 8.0f * Scale, 350.0f * Scale, 30.0f * Scale);
	DrawBar(X + 10.0f * Scale, Y, Width, Height, Movement->GetThrottleInput(), ThrottleColor);
	DrawBar(X + 130.0f * Scale, Y, Width, Height, Movement->GetBrakeInput(), BrakeColor);

	const float SteeringCenter = X + 295.0f * Scale;
	DrawLine(SteeringCenter - 40.0f * Scale, Y + 0.5f * Height, SteeringCenter + 40.0f * Scale, Y + 0.5f * Height, DimColor, 2.0f);
	DrawRect(TextColor, SteeringCenter + (Movement->GetSteeringInput() * 40.0f - 3.0f) * Scale, Y, 6.0f * Scale, Height);
}

void ADrivingHUD::DrawTimes(const ASportsCarPawn& Car, float Scale)
{
	const float X = 30.0f * Scale;
	float Y = 30.0f * Scale;
	UFont* Medium = GEngine->GetMediumFont();
	const TArray<FString> Lines = {
		FString::Printf(TEXT("%.0f fps   %.1f ms"), 1000.0f / FMath::Max(SmoothedFrameMs, 0.1f), SmoothedFrameMs),
		FString::Printf(TEXT("0-100 km/h: %s"), *OptionalText(Timer.GetZeroToHundredSeconds(), TEXT("s"))),
		FString::Printf(TEXT("100-0 km/h: %s"), *OptionalText(Timer.GetBrakingDistanceM(), TEXT("m"))),
		TEXT("W/S gas y freno   A/D dirección   Espacio freno de mano"),
		TEXT("E/Q marchas   G auto/manual   T control de tracción   C cámara   R recolocar")
	};
	DrawRect(PanelColor, X - 12.0f * Scale, Y - 10.0f * Scale, 640.0f * Scale, (24.0f * Lines.Num() + 18.0f) * Scale);
	for (const FString& Line : Lines)
	{
		DrawText(Line, TextColor, X, Y, Medium, 1.2f * Scale);
		Y += 24.0f * Scale;
	}
}

void ADrivingHUD::DrawNotice(float Scale)
{
	const float X = 30.0f * Scale;
	const float Y = Canvas->SizeY - 50.0f * Scale;
	DrawRect(PanelColor, X - 12.0f * Scale, Y - 6.0f * Scale, 430.0f * Scale, 32.0f * Scale);
	DrawText(Credits::Notice(), TextColor, X, Y, GEngine->GetMediumFont(), 1.2f * Scale);
}

void ADrivingHUD::DrawCredits(float Scale)
{
	DrawRect(FLinearColor(0.0f, 0.0f, 0.0f, 0.85f), 0.0f, 0.0f, Canvas->SizeX, Canvas->SizeY);
	const auto& Lines = Credits::Lines();
	const float Margin = 60.0f * Scale;
	const float Step = FMath::Min(34.0f * Scale, (Canvas->SizeY - 2.0f * Margin) / FMath::Max(1, Lines.Num()));
	float Y = Margin;
	for (const TCHAR* Line : Lines)
	{
		DrawText(Line, TextColor, 200.0f * Scale, Y, GEngine->GetMediumFont(), 1.6f * Scale);
		Y += Step;
	}
}

void ADrivingHUD::ToggleCredits()
{
	bShowCredits = !bShowCredits;
}

void ADrivingHUD::DrawBar(float X, float Y, float Width, float Height, float Fraction, const FLinearColor& Color)
{
	DrawRect(FLinearColor(0.15f, 0.15f, 0.15f, 0.8f), X, Y, Width, Height);
	DrawRect(Color, X, Y, Width * FMath::Clamp(Fraction, 0.0f, 1.0f), Height);
}
