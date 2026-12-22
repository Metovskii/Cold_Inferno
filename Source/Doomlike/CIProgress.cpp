#include "CIProgress.h"
#include "CILoc.h"
#include "Kismet/GameplayStatics.h"
#include "HAL/PlatformTime.h"
#include "Misc/DateTime.h"

UCISaveSlot* UCISaveSlot::ActiveSlot = nullptr;
double UCISaveSlot::LastFlush = 0.0;

namespace
{
	using M = ECIMission;
	const FCIMission Missions[UCISaveSlot::NumChapters][3] = {
		{ { M::Time, 300 }, { M::NoDeath, 0 }, { M::Secrets, 0 } },             // 1 Buzlu Cukur
		{ { M::Crystals, 2 }, { M::Damage, 150 }, { M::Time, 420 } },          // 2 Kale Salonu
		{ { M::BossTime, 120 }, { M::Secrets, 0 }, { M::MinHealth, 25 } },     // 3 Ic Kule
		{ { M::AbilityKills, 8 }, { M::Secrets, 0 }, { M::NoDeath, 0 } },      // 4 Kale Sehri
		{ { M::Time, 600 }, { M::Crystals, 3 }, { M::Damage, 250 } },          // 5 Donmus Surlar
		{ { M::BossTime, 150 }, { M::AbilityUses, 4 }, { M::Secrets, 0 } },    // 6 Kraliyet Meydani
		{ { M::NoDeath, 0 }, { M::MinHealth, 30 }, { M::Secrets, 0 } },        // 7 Kemik Mahzenleri
		{ { M::Time, 540 }, { M::AbilityKills, 12 }, { M::Damage, 200 } },     // 8 Kara Su Sarnici
		{ { M::BossTime, 150 }, { M::Secrets, 0 }, { M::Crystals, 2 } },       // 9 Golge Katedrali
		{ { M::BossTime, 240 }, { M::NoDeath, 0 }, { M::AbilityUses, 8 } },    // 10 Kis Kralinin Tahti
	};
}

// ------------------------------------------------------------------ chapter stats

float FCIChapterStats::Seconds() const
{
	if (FrozenSeconds >= 0.0f)
	{
		return FrozenSeconds;
	}
	return StartTime > 0.0 ? float(FPlatformTime::Seconds() - StartTime) : 0.0f;
}

bool FCIChapterStats::Passed(const FCIMission& Mission) const
{
	switch (Mission.Type)
	{
	case M::Time: return Seconds() <= Mission.Param;
	case M::NoDeath: return Deaths == 0;
	case M::Secrets: return SecretsTotal > 0 ? SecretsFound >= SecretsTotal : true;
	case M::Damage: return DamageTaken <= Mission.Param;
	case M::AbilityKills: return AbilityKills >= Mission.Param;
	case M::Crystals: return Crystals >= Mission.Param;
	case M::AbilityUses: return AbilityUses >= Mission.Param;
	case M::BossTime: return BossSeconds >= 0.0f && BossSeconds <= Mission.Param;
	case M::MinHealth: return Deaths == 0 && MinHealth >= Mission.Param;
	default: return false;
	}
}

FString FCIChapterStats::Progress(const FCIMission& Mission) const
{
	switch (Mission.Type)
	{
	case M::Time: return CIProgress::FormatTime(Seconds()) + TEXT(" / ") + CIProgress::FormatTime(Mission.Param);
	case M::NoDeath: return CILoc::Printf(TEXT("\u00D6l\u00FCm: %d"), Deaths);
	case M::Secrets: return FString::Printf(TEXT("%d / %d"), SecretsFound, FMath::Max(SecretsTotal, 0));
	case M::Damage: return FString::Printf(TEXT("%d / %d"), FMath::RoundToInt(DamageTaken), Mission.Param);
	case M::AbilityKills: return FString::Printf(TEXT("%d / %d"), AbilityKills, Mission.Param);
	case M::Crystals: return FString::Printf(TEXT("%d / %d"), Crystals, Mission.Param);
	case M::AbilityUses: return FString::Printf(TEXT("%d / %d"), AbilityUses, Mission.Param);
	case M::BossTime: return BossSeconds >= 0.0f ? CILoc::Printf(TEXT("%d sn"), FMath::CeilToInt(BossSeconds)) : FString(TEXT("--"));
	case M::MinHealth: return CILoc::Printf(TEXT("En d\u00FC\u015F\u00FCk: %d"), FMath::Max(0, FMath::FloorToInt(MinHealth)));
	default: return FString();
	}
}

// ------------------------------------------------------------------ save slot

FString UCISaveSlot::SlotName(int32 Index)
{
	return FString::Printf(TEXT("CI_Slot%d"), Index);
}

UCISaveSlot* UCISaveSlot::Load(int32 Index)
{
	if (UGameplayStatics::DoesSaveGameExist(SlotName(Index), 0))
	{
		if (UCISaveSlot* Loaded = Cast<UCISaveSlot>(UGameplayStatics::LoadGameFromSlot(SlotName(Index), 0)))
		{
			Loaded->SlotIndex = Index;
			Loaded->Chapters.SetNum(NumChapters);
			return Loaded;
		}
	}
	UCISaveSlot* Fresh = Cast<UCISaveSlot>(UGameplayStatics::CreateSaveGameObject(UCISaveSlot::StaticClass()));
	Fresh->SlotIndex = Index;
	Fresh->Chapters.SetNum(NumChapters);
	return Fresh;
}

void UCISaveSlot::Delete(int32 Index)
{
	if (ActiveSlot && ActiveSlot->SlotIndex == Index)
	{
		SetActive(nullptr);
	}
	UGameplayStatics::DeleteGameInSlot(SlotName(Index), 0);
}

UCISaveSlot* UCISaveSlot::Create(int32 Index, int32 InDifficulty)
{
	UCISaveSlot* Slot = Cast<UCISaveSlot>(UGameplayStatics::CreateSaveGameObject(UCISaveSlot::StaticClass()));
	Slot->SlotIndex = Index;
	Slot->bUsed = true;
	Slot->Difficulty = InDifficulty;
	Slot->Created = FDateTime::Now().ToString(TEXT("%d.%m.%Y %H:%M"));
	Slot->LastPlayed = Slot->Created;
	Slot->Chapters.SetNum(NumChapters);
	Slot->Save();
	return Slot;
}

void UCISaveSlot::Save()
{
	LastPlayed = FDateTime::Now().ToString(TEXT("%d.%m.%Y %H:%M"));
	UGameplayStatics::SaveGameToSlot(this, SlotName(SlotIndex), 0);
}

FCIChapterRecord& UCISaveSlot::Record(int32 InChapter)
{
	Chapters.SetNum(NumChapters);
	return Chapters[FMath::Clamp(InChapter, 1, NumChapters) - 1];
}

const FCIChapterRecord* UCISaveSlot::FindRecord(int32 InChapter) const
{
	return Chapters.IsValidIndex(InChapter - 1) ? &Chapters[InChapter - 1] : nullptr;
}

int32 UCISaveSlot::TotalStars() const
{
	int32 Total = 0;
	for (const FCIChapterRecord& R : Chapters) { Total += CIProgress::StarCount(R.Stars); }
	return Total;
}

int32 UCISaveSlot::AchievementCount() const
{
	int32 Count = 0;
	for (int32 i = 0; i < NumAchievements; ++i) { Count += (Achievements >> i) & 1; }
	return Count;
}

UCISaveSlot* UCISaveSlot::Active()
{
	return ActiveSlot;
}

void UCISaveSlot::SetActive(UCISaveSlot* Slot)
{
	if (ActiveSlot == Slot)
	{
		return;
	}
	if (ActiveSlot)
	{
		ActiveSlot->RemoveFromRoot();
	}
	ActiveSlot = Slot;
	if (ActiveSlot)
	{
		ActiveSlot->AddToRoot();  // outlives level loads
	}
	LastFlush = FPlatformTime::Seconds();
}

void UCISaveSlot::FlushTime()
{
	const double Now = FPlatformTime::Seconds();
	if (ActiveSlot && LastFlush > 0.0)
	{
		ActiveSlot->PlaySeconds += float(FMath::Min(Now - LastFlush, 6.0 * 3600.0));
	}
	LastFlush = Now;
}

void UCISaveSlot::SaveActive()
{
	FlushTime();
	if (ActiveSlot)
	{
		ActiveSlot->Save();
	}
}

// ------------------------------------------------------------------ texts and achievements

const FCIMission& CIProgress::Mission(int32 Chapter, int32 Index)
{
	static const FCIMission Showcase[3] = { { ECIMission::AbilityKills, 25 }, { ECIMission::Crystals, 6 }, { ECIMission::Secrets, 0 } };
	if (Chapter == 0)
	{
		return Showcase[FMath::Clamp(Index, 0, 2)];
	}
	return Missions[FMath::Clamp(Chapter, 1, UCISaveSlot::NumChapters) - 1][FMath::Clamp(Index, 0, 2)];
}

FText CIProgress::MissionText(const FCIMission& Mission)
{
	switch (Mission.Type)
	{
	case M::Time: return FText::FromString(CILoc::Printf(TEXT("%d dakika i\u00E7inde bitir"), Mission.Param / 60));
	case M::NoDeath: return CILoc::T(TEXT("Hi\u00E7 \u00F6lmeden bitir"));
	case M::Secrets: return CILoc::T(TEXT("B\u00F6l\u00FCm\u00FCn t\u00FCm gizli alanlar\u0131n\u0131 bul"));
	case M::Damage: return FText::FromString(CILoc::Printf(TEXT("En fazla %d hasar al"), Mission.Param));
	case M::AbilityKills: return FText::FromString(CILoc::Printf(TEXT("Yeteneklerle %d d\u00FC\u015Fman \u00F6ld\u00FCr"), Mission.Param));
	case M::Crystals: return FText::FromString(CILoc::Printf(TEXT("%d buz kristali patlat"), Mission.Param));
	case M::AbilityUses: return FText::FromString(CILoc::Printf(TEXT("%d kez yetenek kullan"), Mission.Param));
	case M::BossTime: return FText::FromString(CILoc::Printf(TEXT("Bossu %d saniyede devir"), Mission.Param));
	case M::MinHealth: return FText::FromString(CILoc::Printf(TEXT("Can\u0131n hi\u00E7 %d alt\u0131na d\u00FC\u015Fmesin"), Mission.Param));
	default: return FText::GetEmpty();
	}
}

int32 CIProgress::StarCount(int32 Mask)
{
	return (Mask & 1) + ((Mask >> 1) & 1) + ((Mask >> 2) & 1);
}

FText CIProgress::AchievementName(int32 Index)
{
	// 0-11 keep their v0.9 order (saved bit masks); 12-19 are new in v0.10.2
	static const TCHAR* Names[] = {
		TEXT("İLK ADIM"), TEXT("KARDİNAL DÜŞTÜ"), TEXT("KOLOS YIKICI"), TEXT("GÖLGE AVCISI"),
		TEXT("KIŞIN SONU"), TEXT("YILDIZ TOPLAYICI"), TEXT("PARLAYAN TAÇ"), TEXT("SIR AVCISI"),
		TEXT("ÖLÜMSÜZ"), TEXT("KATLİAM"), TEXT("BUZ USTASI"), TEXT("KABUS ZAFERİ"),
		TEXT("KASAP ÇIRAĞI"), TEXT("SOĞUK KASAP"), TEXT("KAFA AVCISI"), TEXT("PARAMPARÇA"),
		TEXT("KRİSTAL AVCISI"), TEXT("KEÇİ ÇOBANI"), TEXT("DOKUNULMAZ"), TEXT("TAM CEPHANELİK") };
	static_assert(UE_ARRAY_COUNT(Names) == UCISaveSlot::NumAchievements, "achievement names");
	return CILoc::T(Names[FMath::Clamp(Index, 0, UCISaveSlot::NumAchievements - 1)]);
}

FText CIProgress::AchievementDesc(int32 Index)
{
	static const TCHAR* Descs[] = {
		TEXT("Buzlu Çukur'u bitir"), TEXT("Soğuk Kardinal'i yen"), TEXT("Kar Kolosu'nu yen"), TEXT("Gölge Rahibe'yi yen"),
		TEXT("Kış Kralı'nı yen ve oyunu bitir"), TEXT("12 yıldız topla"), TEXT("24 yıldız topla"),
		TEXT("8 gizli alan bul"), TEXT("Bir bölümü hiç ölmeden bitir"), TEXT("1000 düşman öldür"),
		TEXT("Yeteneklerle 50 düşman öldür"), TEXT("KABUS zorlukta bir boss bölümünü bitir"),
		TEXT("100 düşman öldür"), TEXT("500 düşman öldür"), TEXT("75 kafadan vuruş yap"),
		TEXT("25 donmuş düşmanı paramparça et"), TEXT("10 buz kristali patlat"), TEXT("15 Pas Rahibi'ni yok et"),
		TEXT("Bir bölümü 100'den az hasar alarak bitir"), TEXT("5 silahın hepsini topla") };
	static_assert(UE_ARRAY_COUNT(Descs) == UCISaveSlot::NumAchievements, "achievement texts");
	return CILoc::T(Descs[FMath::Clamp(Index, 0, UCISaveSlot::NumAchievements - 1)]);
}

namespace
{
	/** v0.10.2: about 1-1.5 hours for every achievement (one campaign plus a few replays for stars). */
	void LiveEarned(const UCISaveSlot* Slot, bool* Earned)
	{
		Earned[7] = Slot->Secrets >= 8;
		Earned[9] = Slot->Kills >= 1000;
		Earned[10] = Slot->AbilityKills >= 50;
		Earned[12] = Slot->Kills >= 100;
		Earned[13] = Slot->Kills >= 500;
		Earned[14] = Slot->Headshots >= 75;
		Earned[15] = Slot->Shatters >= 25;
		Earned[16] = Slot->Crystals >= 10;
		Earned[17] = Slot->PriestKills >= 15;
	}

	int32 Grant(UCISaveSlot* Slot, const bool* Earned)
	{
		int32 New = 0;
		for (int32 i = 0; i < UCISaveSlot::NumAchievements; ++i)
		{
			if (Earned[i] && !Slot->HasAchievement(i))
			{
				New |= 1 << i;
			}
		}
		Slot->Achievements |= New;
		return New;
	}
}

int32 CIProgress::CheckLiveAchievements(UCISaveSlot* Slot)
{
	if (!Slot)
	{
		return 0;
	}
	bool Earned[UCISaveSlot::NumAchievements] = {};
	LiveEarned(Slot, Earned);
	return Grant(Slot, Earned);
}

int32 CIProgress::CheckAchievements(UCISaveSlot* Slot, const FCIChapterStats& Stats, bool bAllWeapons)
{
	if (!Slot)
	{
		return 0;
	}
	auto Cleared = [Slot](int32 C) { const FCIChapterRecord* R = Slot->FindRecord(C); return R && R->Clears > 0; };
	const int32 Stars = Slot->TotalStars();
	const bool bBossChapter = Stats.Chapter == 3 || Stats.Chapter == 6 || Stats.Chapter == 9 || Stats.Chapter == 10;
	bool Earned[UCISaveSlot::NumAchievements] = {};
	LiveEarned(Slot, Earned);
	Earned[0] = Cleared(1);
	Earned[1] = Cleared(3);
	Earned[2] = Cleared(6);
	Earned[3] = Cleared(9);
	Earned[4] = Cleared(10);
	Earned[5] = Stars >= 12;
	Earned[6] = Stars >= 24;
	Earned[8] = Stats.Deaths == 0;
	Earned[11] = Slot->Difficulty >= 2 && bBossChapter;
	Earned[18] = Stats.DamageTaken < 100.0f;
	Earned[19] = bAllWeapons;
	return Grant(Slot, Earned);
}

FString CIProgress::FormatTime(float Seconds)
{
	const int32 Total = FMath::Max(0, FMath::FloorToInt(Seconds));
	if (Total >= 3600)
	{
		return FString::Printf(TEXT("%d:%02d:%02d"), Total / 3600, (Total / 60) % 60, Total % 60);
	}
	return FString::Printf(TEXT("%d:%02d"), Total / 60, Total % 60);
}
