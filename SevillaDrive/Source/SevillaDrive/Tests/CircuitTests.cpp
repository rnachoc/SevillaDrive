#include "Core/CircuitRoute.h"
#include "Core/Credits.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	constexpr EAutomationTestFlags TestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	/** Cuadrado de 200 m de lado con un punto cada 4 m. */
	TArray<FVector2D> MakeSquare()
	{
		const TArray<FVector2D> Corners = { FVector2D(0, 0), FVector2D(200, 0), FVector2D(200, 200), FVector2D(0, 200) };
		TArray<FVector2D> Points;
		for (int32 Side = 0; Side < Corners.Num(); ++Side)
		{
			for (int32 Step = 0; Step < 50; ++Step)
			{
				Points.Add(FMath::Lerp(Corners[Side], Corners[(Side + 1) % 4], Step / 50.0));
			}
		}
		return Points;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCircuitMathTest, "SevillaDrive.Core.CircuitMath", TestFlags)
bool FCircuitMathTest::RunTest(const FString& Parameters)
{
	const TArray<FVector2D> Points = MakeSquare();

	TestEqual(TEXT("Avanza al punto más cercano"), CircuitMath::Advance(Points, 0, FVector2D(21.0, 1.0)), 5);
	TestEqual(TEXT("No retrocede"), CircuitMath::Advance(Points, 10, FVector2D(20.0, 0.0)), 10);
	TestEqual(TEXT("Sigue contando al cerrar la vuelta"), CircuitMath::Advance(Points, 198, FVector2D(4.0, 0.0)), 201);
	TestEqual(TEXT("Distancia al eje"), CircuitMath::DistanceToRoute(Points, 5, FVector2D(21.0, 3.0)), 3.0, 1e-6);
	TestTrue(TEXT("Mira por delante de la esquina"), CircuitMath::PointAhead(Points, 48, 18.0).Equals(FVector2D(200.0, 10.0), 1e-6));
	TestTrue(TEXT("Mira por delante de la meta"), CircuitMath::PointAhead(Points, 199, 10.0).Equals(FVector2D(6.0, 0.0), 1e-6));
	TestEqual(TEXT("En recta va al máximo"), CircuitMath::SafeSpeedKmh(Points, 5, 60.0f), 60.0f, 0.01f);
	TestTrue(TEXT("Frena antes de la esquina"), CircuitMath::SafeSpeedKmh(Points, 44, 60.0f) < 50.0f);
	TestTrue(TEXT("Toma la esquina despacio"), CircuitMath::SafeSpeedKmh(Points, 50, 60.0f) < 25.0f);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FCreditsTest, "SevillaDrive.Core.Credits", TestFlags)
bool FCreditsTest::RunTest(const FString& Parameters)
{
	FString Text;
	for (const TCHAR* Line : Credits::Lines())
	{
		Text += Line;
		Text += TEXT("\n");
	}
	for (const TCHAR* Required : { TEXT("© colaboradores de OpenStreetMap"), TEXT("ODbL"), TEXT("MDT05 PNOA-LiDAR"), TEXT("MDS normalizado, LiDAR PNOA"), TEXT("CC-BY 4.0 scne.es"), TEXT("Dirección General del Catastro"), TEXT("Servicio de Parques y Jardines. IDE.Sevilla. Ayuntamiento de Sevilla"), TEXT("CC BY-NC 4.0"), TEXT("Gerencia de Urbanismo de Sevilla") })
	{
		TestTrue(FString::Printf(TEXT("Los créditos incluyen '%s'"), Required), Text.Contains(Required));
	}
	for (const TCHAR* Forbidden : { TEXT("cartografía catastral"), TEXT("información catastral") })
	{
		TestFalse(FString::Printf(TEXT("Los créditos no dicen '%s'"), Forbidden), Text.Contains(Forbidden));
	}
	TestTrue(TEXT("El aviso corto cita OpenStreetMap"), FString(Credits::Notice()).Contains(TEXT("© colaboradores de OpenStreetMap")));
	return true;
}

#endif
