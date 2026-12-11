#include "CIHealthComponent.h"
#include "CIRun.h"
#include "CIAbilityComponent.h"
#include "CIPlayerController.h"
#include "GameFramework/Pawn.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"

UCIHealthComponent::UCIHealthComponent()
{
	PrimaryComponentTick.bCanEverTick = false;
}

void UCIHealthComponent::BeginPlay()
{
	Super::BeginPlay();
	HurtSound = CIAssets::Sound(TEXT("S_Player_Hurt"));
	DeathSound = CIAssets::Sound(TEXT("S_Player_Death"));
	if (AActor* Owner = GetOwner())
	{
		Owner->OnTakeAnyDamage.AddDynamic(this, &UCIHealthComponent::HandleDamage);
	}
}

bool UCIHealthComponent::Heal(float Amount, float MaxHealth)
{
	if (IsDead() || Health >= MaxHealth)
	{
		return false;
	}
	Health = FMath::Min(Health + Amount, MaxHealth);
	return true;
}

bool UCIHealthComponent::AddArmor(float Amount, float MaxArmor)
{
	if (IsDead() || Armor >= MaxArmor)
	{
		return false;
	}
	Armor = FMath::Min(Armor + Amount, MaxArmor);
	return true;
}

void UCIHealthComponent::HandleDamage(AActor* DamagedActor, float Damage, const UDamageType* DamageType, AController* InstigatedBy, AActor* DamageCauser)
{
	if (Damage <= 0.0f || IsDead())
	{
		return;
	}
	if (const UCIAbilityComponent* Abilities = GetOwner() ? GetOwner()->FindComponentByClass<UCIAbilityComponent>() : nullptr)
	{
		if (Abilities->IsInvulnerable())
		{
			return;  // mid-dash
		}
	}
	Damage *= UCIGameSettings::Get()->DamageScale();
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(Cast<APawn>(GetOwner()) ? Cast<APawn>(GetOwner())->GetController() : nullptr))
	{
		const AActor* Source = DamageCauser && DamageCauser->GetInstigator() ? DamageCauser->GetInstigator() : DamageCauser;
		PC->OnPlayerDamaged(Source ? Source->GetActorLocation() : FVector::ZeroVector, Damage);
	}

	const float Soaked = FMath::Min(Armor, Damage * ArmorAbsorb);
	Armor -= Soaked;
	Health = FMath::Max(0.0f, Health - (Damage - Soaked));
	if (const APawn* OwnerPawn = Cast<APawn>(GetOwner()); OwnerPawn && OwnerPawn->IsPlayerControlled())
	{
		FCIRun::OnPlayerHurt(Damage - Soaked, Health);
	}

	const float Now = GetWorld()->GetTimeSeconds();
	LastDamageTime = Now;

	if (IsDead())
	{
		FCIAudio::Play2D(this, DeathSound);
		OnDeath.Broadcast();
	}
	else if (Now - LastHurtSoundTime > 0.3f)
	{
		LastHurtSoundTime = Now;
		FCIAudio::Play2D(this, HurtSound, 1.0f, FMath::FRandRange(0.92f, 1.08f));
	}
}
