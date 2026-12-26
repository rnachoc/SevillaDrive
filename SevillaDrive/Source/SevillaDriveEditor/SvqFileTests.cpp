#include "SvqFile.h"
#include "Misc/AutomationTest.h"

#if WITH_DEV_AUTOMATION_TESTS

namespace
{
	constexpr EAutomationTestFlags TestFlags = EAutomationTestFlags_ApplicationContextMask | EAutomationTestFlags::ProductFilter;

	template <typename ValueType>
	void Append(TArray<uint8>& Bytes, const ValueType& Value)
	{
		Bytes.Append(reinterpret_cast<const uint8*>(&Value), sizeof(Value));
	}

	void AppendText(TArray<uint8>& Bytes, const char* Text)
	{
		const uint32 Length = static_cast<uint32>(FCStringAnsi::Strlen(Text));
		Append(Bytes, Length);
		Bytes.Append(reinterpret_cast<const uint8*>(Text), static_cast<int32>(Length));
	}

	TArray<uint8> MakeFile(uint32 LastIndex)
	{
		TArray<uint8> Bytes = { 'S', 'V', 'Q', '1' };
		Append<uint32>(Bytes, 1);
		AppendText(Bytes, "SM_A");
		AppendText(Bytes, "Calle");
		Append<uint32>(Bytes, 3);
		Append<uint32>(Bytes, 1);
		Append(Bytes, FVector3f(0, 0, 0));
		Append(Bytes, FVector3f(100, 0, 0));
		Append(Bytes, FVector3f(0, 100, 50));
		Append(Bytes, FUintVector3(0, 1, LastIndex));
		return Bytes;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSvqFileTest, "SevillaDrive.Import.SvqFile", TestFlags)
bool FSvqFileTest::RunTest(const FString& Parameters)
{
	TArray<FSvqPart> Parts;
	FString Error;
	const TArray<uint8> Valid = MakeFile(2);

	TestTrue(TEXT("Lee un fichero correcto"), SvqFile::Parse(Valid, Parts, Error));
	if (TestEqual(TEXT("Una malla"), Parts.Num(), 1))
	{
		TestEqual(TEXT("Nombre"), Parts[0].Name, FString(TEXT("SM_A")));
		TestEqual(TEXT("Material"), Parts[0].Material, FString(TEXT("Calle")));
		TestEqual(TEXT("Vértice"), Parts[0].Vertices[2], FVector3f(0, 100, 50));
		TestEqual(TEXT("Triángulo"), Parts[0].Triangles[0].Z, 2u);
	}

	TestFalse(TEXT("Rechaza índices fuera de rango"), SvqFile::Parse(MakeFile(3), Parts, Error));
	TestFalse(TEXT("Rechaza un fichero vacío"), SvqFile::Parse({}, Parts, Error));
	for (int32 Size = 1; Size < Valid.Num(); ++Size)
	{
		if (SvqFile::Parse(MakeArrayView(Valid).Left(Size), Parts, Error))
		{
			AddError(FString::Printf(TEXT("Acepta un fichero cortado en %d bytes"), Size));
		}
	}
	TArray<uint8> Longer = Valid;
	Longer.Add(0);
	TestFalse(TEXT("Rechaza datos sobrantes"), SvqFile::Parse(Longer, Parts, Error));
	return true;
}

#endif
