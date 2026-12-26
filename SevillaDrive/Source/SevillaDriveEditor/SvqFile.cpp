#include "SvqFile.h"

namespace
{
	constexpr ANSICHAR Magic[] = { 'S', 'V', 'Q', '1' };

	/** Lectura secuencial que no se sale de los datos. */
	class FReader
	{
	public:
		explicit FReader(TConstArrayView<uint8> InBytes)
			: Bytes(InBytes)
		{
		}

		bool Read(void* Target, uint64 Size)
		{
			if (Size > static_cast<uint64>(Bytes.Num() - Offset))
			{
				return false;
			}
			FMemory::Memcpy(Target, Bytes.GetData() + Offset, Size);
			Offset += static_cast<int32>(Size);
			return true;
		}

		bool ReadText(FString& Out)
		{
			uint32 Length = 0;
			if (!Read(&Length, sizeof(Length)) || Length > static_cast<uint32>(Bytes.Num() - Offset))
			{
				return false;
			}
			Out = FString::ConstructFromPtrSize(reinterpret_cast<const ANSICHAR*>(Bytes.GetData() + Offset), static_cast<int32>(Length));
			Offset += static_cast<int32>(Length);
			return true;
		}

		template <typename ElementType>
		bool ReadArray(TArray<ElementType>& Out, uint32 Count)
		{
			const uint64 Size = static_cast<uint64>(Count) * sizeof(ElementType);
			if (Size > static_cast<uint64>(Bytes.Num() - Offset))
			{
				return false;
			}
			Out.SetNumUninitialized(static_cast<int32>(Count));
			return Read(Out.GetData(), Size);
		}

		bool IsAtEnd() const { return Offset == Bytes.Num(); }

	private:
		TConstArrayView<uint8> Bytes;
		int32 Offset = 0;
	};

	bool ReadPart(FReader& Reader, FSvqPart& Part)
	{
		uint32 NumVertices = 0;
		uint32 NumTriangles = 0;
		return Reader.ReadText(Part.Name) && Reader.ReadText(Part.Material)
			&& Reader.Read(&NumVertices, sizeof(NumVertices)) && Reader.Read(&NumTriangles, sizeof(NumTriangles))
			&& Reader.ReadArray(Part.Vertices, NumVertices) && Reader.ReadArray(Part.Triangles, NumTriangles);
	}

	bool HasValidIndices(const FSvqPart& Part)
	{
		const uint32 NumVertices = static_cast<uint32>(Part.Vertices.Num());
		return !Part.Triangles.ContainsByPredicate([NumVertices](const FUintVector3& Triangle)
		{
			return Triangle.X >= NumVertices || Triangle.Y >= NumVertices || Triangle.Z >= NumVertices;
		});
	}
}

bool SvqFile::Parse(TConstArrayView<uint8> Bytes, TArray<FSvqPart>& OutParts, FString& OutError)
{
	OutParts.Reset();
	FReader Reader(Bytes);
	ANSICHAR Header[UE_ARRAY_COUNT(Magic)] = {};
	uint32 Count = 0;
	if (!Reader.Read(Header, sizeof(Header)) || FMemory::Memcmp(Header, Magic, sizeof(Magic)) != 0 || !Reader.Read(&Count, sizeof(Count)))
	{
		OutError = TEXT("no es un fichero SVQ1");
		return false;
	}

	for (uint32 Index = 0; Index < Count; ++Index)
	{
		FSvqPart Part;
		if (!ReadPart(Reader, Part))
		{
			OutError = FString::Printf(TEXT("la malla %u de %u está incompleta"), Index + 1, Count);
			return false;
		}
		if (!HasValidIndices(Part))
		{
			OutError = FString::Printf(TEXT("la malla %s usa vértices que no existen"), *Part.Name);
			return false;
		}
		OutParts.Add(MoveTemp(Part));
	}
	if (!Reader.IsAtEnd())
	{
		OutError = TEXT("sobran datos al final");
		return false;
	}
	return true;
}
