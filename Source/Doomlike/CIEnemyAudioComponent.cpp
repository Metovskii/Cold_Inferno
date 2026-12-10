#include "CIEnemyAudioComponent.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "CIPickup.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "PaperFlipbook.h"
#include "PaperFlipbookComponent.h"
#include "GameFramework/Character.h"
#include "GameFramework/DamageType.h"

UCIEnemyAudioComponent::UCIEnemyAudioComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.TickInterval = 0.2f;
}

void UCIEnemyAudioComponent::BeginPlay()
{
	Super::BeginPlay();
	GrowlSound = CIAssets::Sound(TEXT("S_Enemy_Growl"));
	PainSound = CIAssets::Sound(TEXT("S_Enemy_Pain"));
	DeathSound = CIAssets::Sound(TEXT("S_Enemy_Death"));
	AttackSound = CIAssets::Sound(TEXT("S_Enemy_Attack"));
	if (AActor* Owner = GetOwner())
	{
		Owner->OnTakeAnyDamage.AddDynamic(this, &UCIEnemyAudioComponent::HandleDamage);
		Flipbook = Owner->FindComponentByClass<UPaperFlipbookComponent>();
	}
	NextGrowl = GetWorld()->GetTimeSeconds() + FMath::FRandRange(2.0f, 8.0f);
}

void UCIEnemyAudioComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	if (EndPlayReason == EEndPlayReason::Destroyed && !bDead)
	{
		PlayDeath();
	}
	Super::EndPlay(EndPlayReason);
}

void UCIEnemyAudioComponent::PlayDeath()
{
	bDead = true;
	if (AActor* Owner = GetOwner())
	{
		FCIAudio::PlayAt(this, DeathSound, Owner->GetActorLocation(), 1.0f, FMath::FRandRange(0.9f, 1.1f));
		if (FMath::FRand() < 0.5f && GetWorld() && !GetWorld()->bIsTearingDown)
		{
			int32 Amount = 0;
			const ECIPickupType Type = ACIPickup::RandomDropType(this, Amount);
			ACIPickup::SpawnDrop(GetWorld(), Type, Owner->GetActorLocation() - FVector(0.0f, 0.0f, 40.0f), Amount);
		}
	}
}

void UCIEnemyAudioComponent::HandleDamage(AActor* DamagedActor, float Damage, const UDamageType* DamageType, AController* InstigatedBy, AActor* DamageCauser)
{
	const float Now = GetWorld()->GetTimeSeconds();
	if (bDead || Now - LastPain < 0.35f || !DamagedActor)
	{
		return;
	}
	LastPain = Now;
	FCIAudio::PlayAt(this, PainSound, DamagedActor->GetActorLocation(), 1.0f, FMath::FRandRange(0.9f, 1.15f));
}

void UCIEnemyAudioComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if (bDead)
	{
		return;
	}

	// The enemy Blueprints swap to a "Death"/"DeadBody" flipbook when they die.
	if (Flipbook && Flipbook->GetFlipbook())
	{
		const FString Name = Flipbook->GetFlipbook()->GetName();
		if (Name.Contains(TEXT("Death")) || Name.Contains(TEXT("Dead")))
		{
			PlayDeath();
			return;
		}
	}

	const float Now = GetWorld()->GetTimeSeconds();
	APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
	AActor* Owner = GetOwner();

	// Contact bite.
	if (Player && Owner && Now >= NextBite && MeleeDamage > 0.0f
		&& FVector::Dist(Player->GetActorLocation(), Owner->GetActorLocation()) <= MeleeRange + 80.0f)
	{
		NextBite = Now + MeleeCooldown;
		FCIAudio::PlayAt(this, AttackSound, Owner->GetActorLocation(), 0.9f, FMath::FRandRange(0.9f, 1.1f));
		UGameplayStatics::ApplyDamage(Player, MeleeDamage, nullptr, Owner, UDamageType::StaticClass());
		if (ACharacter* Character = Cast<ACharacter>(Player))
		{
			Character->LaunchCharacter((Player->GetActorLocation() - Owner->GetActorLocation()).GetSafeNormal2D() * 350.0f + FVector(0, 0, 120.0f), true, true);
		}
	}

	if (Now < NextGrowl)
	{
		return;
	}
	NextGrowl = Now + FMath::FRandRange(4.0f, 10.0f);
	if (Player && Owner && FVector::Dist(Player->GetActorLocation(), Owner->GetActorLocation()) < 1800.0f)
	{
		FCIAudio::PlayAt(this, GrowlSound, Owner->GetActorLocation(), 0.8f, FMath::FRandRange(0.85f, 1.15f));
	}
}
