#include "CIScores.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/DateTime.h"

namespace { const TCHAR* Slot = TEXT("CIScores"); }

UCIScores* UCIScores::Load()
{
	if (UGameplayStatics::DoesSaveGameExist(Slot, 0))
	{
		if (UCIScores* Loaded = Cast<UCIScores>(UGameplayStatics::LoadGameFromSlot(Slot, 0)))
		{
			return Loaded;
		}
	}
	return Cast<UCIScores>(UGameplayStatics::CreateSaveGameObject(UCIScores::StaticClass()));
}

void UCIScores::Remove(int32 Rank)
{
	UCIScores* Scores = Load();
	if (Scores && Scores->Entries.IsValidIndex(Rank - 1))
	{
		Scores->Entries.RemoveAt(Rank - 1);
		UGameplayStatics::SaveGameToSlot(Scores, Slot, 0);
	}
}

int32 UCIScores::Submit(const FCIScoreEntry& InEntry)
{
	UCIScores* Scores = Load();
	if (!Scores)
	{
		return 0;
	}
	FCIScoreEntry Entry = InEntry;
	Entry.Date = FDateTime::Now().ToString(TEXT("%d.%m.%Y %H:%M"));
	Scores->Entries.Add(Entry);
	// Fastest first; harder difficulty wins ties.
	Scores->Entries.Sort([](const FCIScoreEntry& A, const FCIScoreEntry& B)
	{
		return A.Seconds != B.Seconds ? A.Seconds < B.Seconds : A.Difficulty > B.Difficulty;
	});
	int32 Rank = 0;
	for (int32 i = 0; i < Scores->Entries.Num(); ++i)
	{
		const FCIScoreEntry& E = Scores->Entries[i];
		if (E.Date == Entry.Date && E.Seconds == Entry.Seconds && E.Kills == Entry.Kills)
		{
			Rank = i + 1;
			break;
		}
	}
	if (Scores->Entries.Num() > 5)
	{
		Scores->Entries.SetNum(5);
	}
	UGameplayStatics::SaveGameToSlot(Scores, Slot, 0);
	return Rank <= 5 ? Rank : 0;
}

FString UCIScores::FormatTime(float Seconds)
{
	const int32 Total = FMath::FloorToInt(Seconds);
	return FString::Printf(TEXT("%02d:%02d"), Total / 60, Total % 60);
}
