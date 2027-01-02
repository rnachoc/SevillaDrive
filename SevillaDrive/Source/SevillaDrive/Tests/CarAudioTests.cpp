#include "Misc/AutomationTest.h"
#include "Vehicle/CarAudioComponent.h"

#if WITH_DEV_AUTOMATION_TESTS

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FEngineMixTest, "SevillaDrive.Audio.EngineMix", EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter)
bool FEngineMixTest::RunTest(const FString& Parameters)
{
	const float Loops[] = {900.0f, 2000.0f, 3500.0f};
	for (float Rpm = 500.0f; Rpm <= 4000.0f; Rpm += 50.0f)
	{
		float Power = 0.0f;
		int32 Sounding = 0;
		for (int32 Index = 0; Index < 3; ++Index)
		{
			const float Gain = CarAudio::EngineGain(Rpm, Loops, Index);
			Power += Gain * Gain;
			Sounding += Gain > 0.001f ? 1 : 0;
		}
		TestTrue(TEXT("La potencia no cambia"), FMath::IsNearlyEqual(Power, 1.0f, 0.001f));
		TestTrue(TEXT("Suenan uno o dos bucles"), Sounding >= 1 && Sounding <= 2);
	}
	TestEqual(TEXT("En su régimen suena solo"), CarAudio::EngineGain(2000.0f, Loops, 1), 1.0f);
	TestEqual(TEXT("Fuera de la lista no suena"), CarAudio::EngineGain(2000.0f, Loops, 7), 0.0f);
	return true;
}

#endif
