#include "CIRun.h"
#include "CIAbilityComponent.h"
#include "CIHealthComponent.h"
#include "CIWeaponComponent.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "HAL/PlatformTime.h"

uint32 FCIRun::Abilities = 0;
bool FCIRun::bTransition = false;
FCIPlayerSnapshot FCIRun::Pending;
FCIPlayerSnapshot FCIRun::LevelEntry;
TSet<FString> FCIRun::VisitedLevels;
int32 FCIRun::SecretsTotal = 0;
int32 FCIRun::FirstChapter = 1;
bool FCIRun::bChapterStart = false;
int32 FCIRun::JumpChapter = 0;
FCIChapterStats FCIRun::Stats;
FCIRun::FCheckpoint FCIRun::Checkpoint;
bool FCIRun::bEndless = false;
int32 FCIRun::EndlessWave = 0;
bool FCIRun::bShowcase = false;

bool FCIRun::IsDemoBuild()
{
	static const bool bDemo = FParse::Param(FCommandLine::Get(), TEXT("CIDemoBuild")) || !FPackageName::DoesPackageExist(FirstMap());
	return bDemo;
}

void FCIRun::StartEndless(const UObject* WorldContext)
{
	Reset();
	UCISaveSlot::SetActive(nullptr);
	bEndless = true;
	EndlessWave = 0;
	bChapterStart = true;
	BeginChapter(1);
	UGameplayStatics::OpenLevel(WorldContext, FName(FirstMap()));
}

void FCIRun::PrepareShowcase()
{
	Reset();
	UCISaveSlot::SetActive(nullptr);
	bShowcase = true;
	bChapterStart = true;
	BeginChapter(0);
	UCIAbilityComponent::ResetCooldowns();
	for (int32 i = 0; i < NumAbilities; ++i)
	{
		UnlockAbility(i);
	}
	Pending.Owned.Init(true, UCIWeaponComponent::NumWeapons);
	Pending.Ammo.Init(999, static_cast<int32>(ECIAmmoType::Belt) + 1);   // GiveAmmo stops at each type's maximum
	Pending.Weapon = UCIWeaponComponent::WShotgun;
	Pending.Health = 200.0f;
	Pending.Armor = 200.0f;
	Pending.bValid = true;
	Pending.Level = FPackageName::GetShortName(FString(ShowcaseMap()));
	bTransition = true;
}

void FCIRun::StartShowcase(const UObject* WorldContext)
{
	PrepareShowcase();
	UGameplayStatics::OpenLevel(WorldContext, FName(ShowcaseMap()));
}

FString FCIRun::EndlessSpec(int32 Number)
{
	TArray<FString> Parts;
	auto Add = [&Parts](const TCHAR* Name, int32 Count)
	{
		if (Count > 0)
		{
			Parts.Add(FString::Printf(TEXT("%s:%d"), Name, Count));
		}
	};
	const int32 N = FMath::Max(1, Number);
	const bool bBossWave = N % 5 == 0;
	if (bBossWave)
	{
		// The four bosses in turn; the Winter King only after the player had a chance at all three abilities.
		static const TCHAR* Order[] = { TEXT("Boss"), TEXT("Kolos"), TEXT("Rahibe"), TEXT("KisKrali") };
		Add(Order[(N / 5 - 1) % 4], 1);
	}
	const float Share = bBossWave ? 0.4f : 1.0f;
	const int32 Total = FMath::RoundToInt(FMath::Min(7 + 2.2f * N, 44.0f) * Share);
	const int32 Brutes = N >= 6 ? FMath::Min(1 + (N - 6) / 4, 4) : 0;
	const int32 Priests = N >= 4 ? FMath::Min(1 + (N - 4) / 3, 5) : 0;
	const int32 Shades = N >= 7 ? FMath::Min((N - 4) / 3, 6) : 0;
	const int32 Bombers = N >= 3 ? FMath::Min(N / 2, 8) : 0;
	const int32 Bats = N >= 2 ? FMath::Min(1 + N / 2, 9) : 0;
	Add(TEXT("PasDevi"), FMath::RoundToInt(Brutes * Share));
	Add(TEXT("PasRahibi"), FMath::RoundToInt(Priests * Share));
	Add(TEXT("Golge"), FMath::RoundToInt(Shades * Share));
	Add(TEXT("Bombaci"), FMath::RoundToInt(Bombers * Share));
	Add(TEXT("Yarasa"), FMath::RoundToInt(Bats * Share));
	const int32 Rest = FMath::Max(4, Total - FMath::RoundToInt((Brutes + Priests + Shades + Bombers + Bats) * Share));
	Add(TEXT("Kosucu"), Rest / 2);
	Add(TEXT("Kultist"), Rest - Rest / 2);
	return FString::Join(Parts, TEXT(", "));
}

float FCIRun::EndlessHealthScale(bool bBoss)
{
	if (!bEndless)
	{
		return 1.0f;
	}
	return bBoss ? 0.45f + 0.025f * EndlessWave : 1.0f + 0.05f * FMath::Max(0, EndlessWave - 5);
}

int32 FCIRun::LevelChapter(const UObject* WorldContext)
{
	const FString Level = LevelName(WorldContext);
	for (int32 c = 1; c <= NumChapters; ++c)
	{
		if (FPackageName::GetShortName(ChapterMap(c)) == Level)
		{
			return c;
		}
	}
	return 0;
}

void FCIRun::BeginChapter(int32 Chapter)
{
	Stats = FCIChapterStats();
	Stats.Chapter = bShowcase ? 0 : FMath::Clamp(Chapter, 1, NumChapters);
	Stats.StartTime = FPlatformTime::Seconds();
}

void FCIRun::OnKill(bool bByAbility, bool bBoss)
{
	++Stats.Kills;
	Stats.AbilityKills += bByAbility ? 1 : 0;
	if (bBoss && Stats.BossStart > 0.0)
	{
		Stats.BossSeconds = float(FPlatformTime::Seconds() - Stats.BossStart);
	}
	if (UCISaveSlot* Slot = UCISaveSlot::Active())
	{
		++Slot->Kills;
		Slot->AbilityKills += bByAbility ? 1 : 0;
		Slot->BossKills += bBoss ? 1 : 0;
	}
}

void FCIRun::OnSecret(int32 Chapter)
{
	if (Chapter == Stats.Chapter)
	{
		++Stats.SecretsFound;
	}
	if (UCISaveSlot* Slot = UCISaveSlot::Active())
	{
		++Slot->Secrets;
	}
}

void FCIRun::OnAbilityUsed()
{
	++Stats.AbilityUses;
}

void FCIRun::OnCrystal()
{
	++Stats.Crystals;
	if (UCISaveSlot* Slot = UCISaveSlot::Active())
	{
		++Slot->Crystals;
	}
}

void FCIRun::OnPlayerHurt(float Damage, float HealthAfter)
{
	Stats.DamageTaken += Damage;
	Stats.MinHealth = FMath::Min(Stats.MinHealth, HealthAfter);
}

void FCIRun::OnBossSpawned()
{
	Stats.BossStart = FPlatformTime::Seconds();
	Stats.BossSeconds = -1.0f;
}

void FCIRun::OnPlayerDeath()
{
	++Stats.Deaths;
	if (UCISaveSlot* Slot = UCISaveSlot::Active())
	{
		++Slot->Deaths;
		UCISaveSlot::SaveActive();
	}
}

const TCHAR* FCIRun::ChapterMap(int32 Chapter)
{
	static const TCHAR* Maps[] = { TEXT("/Game/ColdInferno/Maps/MAP_04_Sehir"), TEXT("/Game/ColdInferno/Maps/MAP_05_Surlar"),
		TEXT("/Game/ColdInferno/Maps/MAP_06_Meydan"), TEXT("/Game/ColdInferno/Maps/MAP_07_Mahzen"), TEXT("/Game/ColdInferno/Maps/MAP_08_Sarnic"),
		TEXT("/Game/ColdInferno/Maps/MAP_09_Katedral"), TEXT("/Game/ColdInferno/Maps/MAP_10_Taht") };
	return Chapter <= 3 ? FirstMap() : Maps[FMath::Clamp(Chapter, 4, NumChapters) - 4];
}

const TCHAR* FCIRun::ChapterName(int32 Chapter)
{
	if (Chapter == 0)
	{
		return TEXT("DEMO \u00B7 Buz K\u0131yameti");
	}
	static const TCHAR* Names[] = { TEXT("1 \u00B7 Buzlu \u00C7ukur"), TEXT("2 \u00B7 Kale Salonu"), TEXT("3 \u00B7 \u0130\u00E7 Kule"),
		TEXT("4 \u00B7 Kale \u015Eehri"), TEXT("5 \u00B7 Donmu\u015F Surlar"), TEXT("6 \u00B7 Kraliyet Meydan\u0131"),
		TEXT("7 \u00B7 Kemik Mahzenleri"), TEXT("8 \u00B7 Kara Su Sarn\u0131c\u0131"), TEXT("9 \u00B7 G\u00F6lge Katedrali"),
		TEXT("10 \u00B7 K\u0131\u015F Kral\u0131n\u0131n Taht\u0131") };
	return Names[FMath::Clamp(Chapter, 1, NumChapters) - 1];
}

void FCIRun::StartChapter(const UObject* WorldContext, int32 Chapter)
{
	Chapter = FMath::Clamp(Chapter, 1, NumChapters);
	Reset();
	FirstChapter = Chapter;
	bChapterStart = true;
	BeginChapter(Chapter);
	const UCISaveSlot* Slot = UCISaveSlot::Active();
	if (Slot && Slot->bHasKit && Slot->Chapter == Chapter && Chapter > 1)
	{
		// Continue: exactly what the player carried out of the previous chapter.
		Pending.Owned = Slot->KitOwned;
		Pending.Ammo = Slot->KitAmmo;
		Pending.Weapon = Slot->KitWeapon;
		Pending.Health = FMath::Max(Slot->KitHealth, 25.0f);
		Pending.Armor = Slot->KitArmor;
		Pending.bValid = true;
		Pending.Level = FPackageName::GetShortName(ChapterMap(Chapter));
		Abilities = uint32(Slot->KitAbilities);
		bTransition = true;
		JumpChapter = Chapter <= 3 ? Chapter : 0;
	}
	else if (Chapter > 1)
	{
		// What a player would carry on arrival: weapons found so far, a fair amount of ammo, the bosses' abilities.
		FCIPlayerSnapshot& Kit = Pending;
		Kit.Owned = { true, Chapter >= 2, Chapter >= 3, Chapter >= 4, Chapter >= 7 };
		Kit.Ammo.SetNumZeroed(static_cast<int32>(ECIAmmoType::Belt) + 1);
		Kit.Ammo[static_cast<int32>(ECIAmmoType::Bullets)] = 80;
		Kit.Ammo[static_cast<int32>(ECIAmmoType::Shells)] = Chapter >= 2 ? 24 : 0;
		Kit.Ammo[static_cast<int32>(ECIAmmoType::Belt)] = Chapter >= 3 ? 160 : 0;
		Kit.Ammo[static_cast<int32>(ECIAmmoType::Cells)] = Chapter >= 7 ? 250 : Chapter >= 4 ? 160 : 0;   // v0.10.2: lighter plasma
		Kit.Weapon = Chapter >= 4 ? 3 : Chapter >= 3 ? 2 : 1;
		Kit.Health = 100.0f;
		Kit.Armor = Chapter >= 7 ? 100.0f : Chapter >= 4 ? 50.0f : 0.0f;
		Kit.bValid = true;
		Kit.Level = FPackageName::GetShortName(ChapterMap(Chapter));
		if (Chapter >= 4) { UnlockAbility(0); }
		if (Chapter >= 7) { UnlockAbility(1); }
		if (Chapter >= 10) { UnlockAbility(2); }
		bTransition = true;
		JumpChapter = Chapter <= 3 ? Chapter : 0;
	}
	UGameplayStatics::OpenLevel(WorldContext, FName(ChapterMap(Chapter)));
}

void FCIPlayerSnapshot::Capture(const APawn* Pawn)
{
	bValid = false;
	Owned.Reset();
	Ammo.Reset();
	if (!Pawn)
	{
		return;
	}
	if (const UCIWeaponComponent* Weapons = Pawn->FindComponentByClass<UCIWeaponComponent>())
	{
		for (int32 i = 0; i < UCIWeaponComponent::NumWeapons; ++i) { Owned.Add(Weapons->IsOwned(i)); }
		for (int32 t = 0; t <= static_cast<int32>(ECIAmmoType::Belt); ++t) { Ammo.Add(Weapons->GetAmmo(static_cast<ECIAmmoType>(t))); }
		Weapon = Weapons->GetCurrentIndex();
	}
	if (const UCIHealthComponent* HealthComp = Pawn->FindComponentByClass<UCIHealthComponent>())
	{
		Health = FMath::Max(HealthComp->Health, 1.0f);
		Armor = HealthComp->Armor;
	}
	bValid = true;
}

void FCIPlayerSnapshot::Apply(APawn* Pawn) const
{
	if (!bValid || !Pawn)
	{
		return;
	}
	if (UCIWeaponComponent* Weapons = Pawn->FindComponentByClass<UCIWeaponComponent>())
	{
		for (int32 i = 0; i < Owned.Num(); ++i)
		{
			if (Owned[i] && !Weapons->IsOwned(i))
			{
				Weapons->GiveWeapon(i, 0);
			}
		}
		for (int32 t = 1; t < Ammo.Num(); ++t)
		{
			const int32 Missing = Ammo[t] - Weapons->GetAmmo(static_cast<ECIAmmoType>(t));
			if (Missing > 0)
			{
				Weapons->GiveAmmo(static_cast<ECIAmmoType>(t), Missing);
			}
		}
		if (Weapons->IsOwned(Weapon))
		{
			Weapons->SelectWeapon(Weapon);
		}
	}
	if (UCIHealthComponent* HealthComp = Pawn->FindComponentByClass<UCIHealthComponent>())
	{
		HealthComp->Health = Health;
		HealthComp->Armor = Armor;
	}
}

void FCIRun::TravelTo(const UObject* WorldContext, const FString& Level, const APawn* Pawn)
{
	Pending.Capture(Pawn);
	Pending.Level = FPackageName::GetShortName(Level);
	bTransition = true;
	UGameplayStatics::OpenLevel(WorldContext, FName(*Level));
}

FString FCIRun::LevelName(const UObject* WorldContext)
{
	return UGameplayStatics::GetCurrentLevelName(WorldContext, true);
}

void FCIRun::Reset()
{
	Abilities = 0;
	bTransition = false;
	Pending = FCIPlayerSnapshot();
	LevelEntry = FCIPlayerSnapshot();
	VisitedLevels.Reset();
	SecretsTotal = 0;
	FirstChapter = 1;
	JumpChapter = 0;
	Checkpoint = FCheckpoint();
	bEndless = false;
	EndlessWave = 0;
	bShowcase = false;
}
