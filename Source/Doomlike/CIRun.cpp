#include "CIRun.h"
#include "CIHealthComponent.h"
#include "CIWeaponComponent.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/PackageName.h"

uint32 FCIRun::Abilities = 0;
bool FCIRun::bTransition = false;
FCIPlayerSnapshot FCIRun::Pending;
FCIPlayerSnapshot FCIRun::LevelEntry;
TSet<FString> FCIRun::VisitedLevels;
int32 FCIRun::SecretsTotal = 0;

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
}
