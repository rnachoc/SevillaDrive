#include "TrafficFile.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	using FRow = TArray<TSharedPtr<FJsonValue>>;

	FTrafficPath ReadPath(const FRow& Rows)
	{
		FTrafficPath Path;
		for (const TSharedPtr<FJsonValue>& Row : Rows)
		{
			const FRow& Point = Row->AsArray();
			if (Point.Num() == 3)
			{
				Path.Points.Add(FVector(Point[0]->AsNumber(), Point[1]->AsNumber(), Point[2]->AsNumber()));
			}
		}
		Path.Measure();
		return Path;
	}

	TArray<int32> ReadIndices(const FRow& Values)
	{
		TArray<int32> Result;
		for (const TSharedPtr<FJsonValue>& Value : Values)
		{
			Result.Add(static_cast<int32>(Value->AsNumber()));
		}
		return Result;
	}

	TArray<FLanePoint> ReadLanePoints(const FRow& Rows)
	{
		TArray<FLanePoint> Result;
		for (const TSharedPtr<FJsonValue>& Row : Rows)
		{
			const FRow& Pair = Row->AsArray();
			Result.Add({ static_cast<int32>(Pair[0]->AsNumber()), static_cast<float>(Pair[1]->AsNumber()) });
		}
		return Result;
	}

	FTrafficLane ReadLane(const FJsonObject& Row)
	{
		FTrafficLane Lane;
		Lane.Path = ReadPath(Row.GetArrayField(TEXT("points")));
		Lane.Speed = static_cast<float>(Row.GetNumberField(TEXT("speed")));
		Lane.Rank = static_cast<int32>(Row.GetNumberField(TEXT("rank")));
		Lane.bTurn = Row.GetBoolField(TEXT("turn"));
		Lane.bSource = Row.GetBoolField(TEXT("source"));
		Lane.Next = ReadIndices(Row.GetArrayField(TEXT("next")));
		Lane.Conflicts = ReadIndices(Row.GetArrayField(TEXT("conflicts")));
		for (const TSharedPtr<FJsonValue>& Stop : Row.GetArrayField(TEXT("stops")))
		{
			const FRow& Values = Stop->AsArray();
			Lane.Stops.Add({ static_cast<float>(Values[0]->AsNumber()), static_cast<int32>(Values[1]->AsNumber()), static_cast<int32>(Values[2]->AsNumber()) });
		}
		return Lane;
	}

	FFootCrossing ReadCrossing(const FJsonObject& Row)
	{
		FFootCrossing Crossing;
		Crossing.Ends = ReadLanePoints(Row.GetArrayField(TEXT("ends")));
		Crossing.Path = ReadPath(Row.GetArrayField(TEXT("line")));
		Crossing.Lanes = ReadLanePoints(Row.GetArrayField(TEXT("lanes")));
		for (const TSharedPtr<FJsonValue>& Signal : Row.GetArrayField(TEXT("signals")))
		{
			const TArray<int32> Pair = ReadIndices(Signal->AsArray());
			Crossing.Signals.Add({ 0.0f, Pair[0], Pair[1] });
		}
		return Crossing;
	}

	bool Validate(const FTrafficNetwork& Network, FString& OutError)
	{
		for (int32 Index = 0; Index < Network.Lanes.Num(); ++Index)
		{
			const FTrafficLane& Lane = Network.Lanes[Index];
			bool bValid = Lane.Path.Points.Num() > 1;
			for (const TArray<int32>* Links : { &Lane.Next, &Lane.Conflicts })
			{
				for (const int32 Link : *Links)
				{
					bValid &= Network.Lanes.IsValidIndex(Link);
				}
			}
			for (const FTrafficStop& Stop : Lane.Stops)
			{
				bValid &= Network.Controllers.IsValidIndex(Stop.Controller);
			}
			if (!bValid)
			{
				OutError = FString::Printf(TEXT("El carril %d apunta fuera de la red."), Index);
				return false;
			}
		}
		for (const FFootCrossing& Crossing : Network.Crossings)
		{
			if (Crossing.Ends.Num() != 2 || !Network.Walks.IsValidIndex(Crossing.Ends[0].Lane) || !Network.Walks.IsValidIndex(Crossing.Ends[1].Lane))
			{
				OutError = TEXT("Hay un paso de peatones sin aceras.");
				return false;
			}
		}
		return !Network.Lanes.IsEmpty();
	}
}

bool ReadTrafficNetwork(const FString& Json, FTrafficNetwork& OutNetwork, FString& OutError)
{
	TSharedPtr<FJsonObject> Root;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) || !Root)
	{
		OutError = TEXT("El archivo de tráfico no es JSON válido.");
		return false;
	}
	OutNetwork = FTrafficNetwork();
	for (const TSharedPtr<FJsonValue>& Lane : Root->GetArrayField(TEXT("lanes")))
	{
		OutNetwork.Lanes.Add(ReadLane(*Lane->AsObject()));
	}
	OutNetwork.Controllers = ReadIndices(Root->GetArrayField(TEXT("controllers")));
	for (const TSharedPtr<FJsonValue>& Walk : Root->GetArrayField(TEXT("walks")))
	{
		FFootpath& Path = OutNetwork.Walks.AddDefaulted_GetRef();
		Path.Path = ReadPath(Walk->AsObject()->GetArrayField(TEXT("points")));
		Path.bLoop = Walk->AsObject()->GetBoolField(TEXT("loop"));
	}
	for (const TSharedPtr<FJsonValue>& Crossing : Root->GetArrayField(TEXT("crossings")))
	{
		OutNetwork.Crossings.Add(ReadCrossing(*Crossing->AsObject()));
	}
	return Validate(OutNetwork, OutError);
}
