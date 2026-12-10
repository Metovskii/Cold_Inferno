#include "CIArenaDirector.h"
#include "CIAssets.h"
#include "CIEnemy.h"
#include "CIBoss.h"
#include "CIPortal.h"
#include "CIPickup.h"
#include "CIGameSettings.h"
#include "CIPlayerController.h"
#include "CISpriteActor.h"
#include "EngineUtils.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "PaperFlipbook.h"
#include "PaperFlipbookComponent.h"

ACIArenaDirector::ACIArenaDirector()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.1f;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
}

void ACIArenaDirector::BeginPlay()
{
	Super::BeginPlay();

	if (SpawnPoints.Num() == 0)
	{
		for (TActorIterator<AActor> It(GetWorld()); It; ++It)
		{
			if (It->ActorHasTag(SpawnTag))
			{
				SpawnPoints.Add(*It);
			}
		}
	}
	for (UTexture2D* Tex : CIAssets::Frames(TEXT("FX"), TEXT("T_PlasmaBurst_"), 6)) { SpawnFrames.Add(Tex); }
	SpawnSound = CIAssets::Sound(TEXT("S_Plasma_Explode"));
	WaveStartTime = -1.0f;
	if (bAutoStart)
	{
		StartArena();
	}
}

void ACIArenaDirector::StartArena()
{
	if (bStarted)
	{
		return;
	}
	bStarted = true;
	WaveStartTime = GetWorld()->GetTimeSeconds() + FirstWaveDelay;
}

void ACIArenaDirector::Announce(const FString& Text)
{
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetWorld()->GetFirstPlayerController()))
	{
		PC->ShowMessage(FText::FromString(Text));
	}
}

void ACIArenaDirector::Resupply()
{
	// Find the floor under the director, then drop the pickups in a ring around that point.
	FVector Floor = GetActorLocation();
	FHitResult Hit;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(CIResupply), false, this);
	if (GetWorld()->LineTraceSingleByChannel(Hit, Floor, Floor - FVector(0, 0, 3000), ECC_WorldStatic, Params))
	{
		Floor = Hit.ImpactPoint;
	}
	for (int32 i = 0; i < ResupplyPerWave; ++i)
	{
		const float A = 2.0f * PI * i / FMath::Max(1, ResupplyPerWave);
		int32 Amount = 0;
		const ECIPickupType Type = ACIPickup::RandomDropType(this, Amount);
		ACIPickup::SpawnDrop(GetWorld(), Type, Floor + FVector(FMath::Cos(A) * 260.0f, FMath::Sin(A) * 260.0f, 40.0f), Amount * 2);
	}
	TArray<UTexture2D*> Frames;
	for (UTexture2D* Tex : SpawnFrames) { Frames.Add(Tex); }
	ACISpriteActor::SpawnFX(GetWorld(), Floor + FVector(0, 0, 80), Frames, 0.07f, 260.0f, FLinearColor(1.0f, 0.75f, 0.35f), 12000.0f);
}

void ACIArenaDirector::StartWave(int32 Index)
{
	WaveIndex = Index;
	Queue.Reset();
	TArray<FString> Parts;
	Waves[Index].ParseIntoArray(Parts, TEXT(","), true);
	for (FString Part : Parts)
	{
		FString Name, CountText;
		Part.TrimStartAndEndInline();
		if (!Part.Split(TEXT(":"), &Name, &CountText))
		{
			Name = Part;
			CountText = TEXT("1");
		}
		Name.TrimStartAndEndInline();
		FString Path = Name.StartsWith(TEXT("/")) ? Name : FString::Printf(TEXT("/Game/ColdInferno/Enemies/BP_Enemy_%s"), *Name);
		const FString AssetName = FPaths::GetBaseFilename(Path);
		const FString ClassPath = FString::Printf(TEXT("%s.%s_C"), *Path, *AssetName);
		UClass* Class = LoadClass<AActor>(nullptr, *ClassPath);
		if (!Class)
		{
			UE_LOG(LogTemp, Warning, TEXT("[ColdInferno] Arena: enemy class not found: %s"), *ClassPath);
			continue;
		}
		for (int32 i = 0; i < FCString::Atoi(*CountText); ++i)
		{
			Queue.Add(Class);
		}
	}
	// Mix the types so they do not arrive in blocks.
	for (int32 i = Queue.Num() - 1; i > 0; --i)
	{
		Queue.Swap(i, FMath::RandRange(0, i));
	}
	NextSpawnTime = GetWorld()->GetTimeSeconds();
	if (Waves[Index].Contains(TEXT("Boss")))
	{
		Announce(TEXT("SO\u011EUK KARD\u0130NAL UYANDI!"));
	}
	else
	{
		Announce(FString::Printf(TEXT("DALGA %d / %d"), Index + 1, Waves.Num()));
	}
}

void ACIArenaDirector::SpawnNext()
{
	if (Queue.Num() == 0 || SpawnPoints.Num() == 0)
	{
		return;
	}
	TSubclassOf<AActor> Class = Queue.Pop();
	AActor* Point = Class && Class->IsChildOf(ACIBoss::StaticClass()) ? BossSpawnPoint.Get() : nullptr;
	for (int32 Tries = 0; Tries < SpawnPoints.Num() && !Point; ++Tries)
	{
		Point = SpawnPoints[NextSpawnPoint % SpawnPoints.Num()];
		NextSpawnPoint++;
	}
	if (!Point)
	{
		return;
	}

	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AdjustIfPossibleButAlwaysSpawn;
	const FVector Location = Point->GetActorLocation() + FVector(FMath::FRandRange(-60.0f, 60.0f), FMath::FRandRange(-60.0f, 60.0f), 0.0f);
	AActor* Spawned = GetWorld()->SpawnActor<AActor>(Class, Location, Point->GetActorRotation(), Params);
	if (!Spawned)
	{
		return;
	}
	if (ACIEnemy* Enemy = Cast<ACIEnemy>(Spawned))
	{
		Enemy->bStartAwake = true;
	}
	if (APawn* Pawn = Cast<APawn>(Spawned))
	{
		if (!Pawn->GetController())
		{
			Pawn->SpawnDefaultController();
		}
	}
	Alive.Add(Spawned);

	TArray<UTexture2D*> Frames;
	for (UTexture2D* Tex : SpawnFrames) { Frames.Add(Tex); }
	ACISpriteActor::SpawnFX(GetWorld(), Location, Frames, 0.07f, 200.0f, FLinearColor(0.3f, 0.9f, 1.0f), 15000.0f);
	FCIAudio::PlayAt(this, SpawnSound, Location, 0.7f, 1.3f);
}

bool ACIArenaDirector::IsAlive(const AActor* Actor) const
{
	if (!IsValid(Actor))
	{
		return false;
	}
	if (const ACIEnemy* Enemy = Cast<ACIEnemy>(Actor))
	{
		return !Enemy->IsDead();
	}
	// The project's original BP_Enemy switches to a death flipbook instead of being destroyed.
	if (UPaperFlipbookComponent* Flipbook = const_cast<AActor*>(Actor)->FindComponentByClass<UPaperFlipbookComponent>())
	{
		const FString Name = GetNameSafe(Flipbook->GetFlipbook());
		return !(Name.Contains(TEXT("Death")) || Name.Contains(TEXT("Dead")));
	}
	return true;
}

void ACIArenaDirector::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bStarted || bFinished || Waves.Num() == 0)
	{
		return;
	}
	const float Now = GetWorld()->GetTimeSeconds();

	if (WaveStartTime >= 0.0f)
	{
		if (Now >= WaveStartTime)
		{
			WaveStartTime = -1.0f;
			StartWave(WaveIndex + 1);
		}
		return;
	}

	if (Queue.Num() > 0)
	{
		if (Now >= NextSpawnTime)
		{
			NextSpawnTime = Now + SpawnInterval;
			SpawnNext();
		}
		return;
	}

	Alive.RemoveAll([this](const TObjectPtr<AActor>& Actor) { return !IsAlive(Actor); });
	if (Alive.Num() > 0)
	{
		return;
	}
	// Minions called in by a boss are not in Alive: check every enemy around the arena.
	for (TActorIterator<ACIEnemy> It(GetWorld()); It; ++It)
	{
		if (!It->IsDead() && FVector::Dist2D(It->GetActorLocation(), GetActorLocation()) <= ArenaRadius)
		{
			return;
		}
	}

	if (WaveIndex + 1 >= Waves.Num())
	{
		bFinished = true;
		Announce(FinishMessage);
		if (PortalToOpen)
		{
			PortalToOpen->Activate();
		}
		FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Pickup_Weapon")), 1.0f, 0.7f);
		return;
	}
	Announce(FString::Printf(TEXT("DALGA %d TEM\u0130ZLEND\u0130  \u00B7  \u0130kmal geldi"), WaveIndex + 1));
	Resupply();
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_Pickup_Armor")), 1.0f, 0.8f);
	WaveStartTime = Now + TimeBetweenWaves;
}
