#include "CISpriteActor.h"
#include "CIAssets.h"
#include "Components/MaterialBillboardComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Texture2D.h"
#include "Engine/World.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInstanceDynamic.h"

ACISpriteActor::ACISpriteActor()
{
	PrimaryActorTick.bCanEverTick = true;

	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	SetRootComponent(Root);

	Billboard = CreateDefaultSubobject<UMaterialBillboardComponent>(TEXT("Billboard"));
	Billboard->SetupAttachment(Root);
	Billboard->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Billboard->CastShadow = false;

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Root);
	Light->SetCastShadows(false);
	Light->SetAttenuationRadius(700.0f);
	Light->SetIntensity(0.0f);
	Light->SetVisibility(false);

	Blocker = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Blocker"));
	Blocker->SetupAttachment(Root);
	Blocker->InitCapsuleSize(40.0f, 60.0f);
	Blocker->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Blocker->SetCanEverAffectNavigation(false);
}

ACISpriteActor* ACISpriteActor::SpawnFX(UWorld* World, const FVector& Location, const TArray<UTexture2D*>& InFrames,
	float InFrameTime, float InWorldSize, FLinearColor InLightColor, float InLightIntensity)
{
	if (!World || InFrames.Num() == 0)
	{
		return nullptr;
	}
	const FTransform SpawnTransform(Location);
	ACISpriteActor* FX = World->SpawnActorDeferred<ACISpriteActor>(ACISpriteActor::StaticClass(), SpawnTransform,
		nullptr, nullptr, ESpawnActorCollisionHandlingMethod::AlwaysSpawn);
	if (!FX)
	{
		return nullptr;
	}
	for (UTexture2D* Tex : InFrames)
	{
		FX->Frames.Add(Tex);
	}
	FX->FrameTime = InFrameTime;
	// A burst right in front of the eyes must not cover the whole screen: close ones are drawn smaller.
	float Size = InWorldSize;
	const APlayerController* PC = World->GetFirstPlayerController();
	if (PC && PC->PlayerCameraManager)
	{
		const float Distance = FVector::Dist(PC->PlayerCameraManager->GetCameraLocation(), Location);
		Size = FMath::Min(Size, FMath::Max(InWorldSize * 0.12f, Distance * 0.5f));
	}
	FX->WorldSize = Size;
	FX->bLoop = false;
	FX->bDestroyWhenFinished = true;
	FX->bStandOnGround = false;
	FX->LightColor = InLightColor;
	FX->LightIntensity = InLightIntensity;
	FX->FinishSpawning(SpawnTransform);
	return FX;
}

void ACISpriteActor::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	SpriteMID = nullptr;
	ShownFrame = -1;
	SetupSprite();
}

void ACISpriteActor::BeginPlay()
{
	Super::BeginPlay();
	Elapsed = 0.0f;
	ShownFrame = -1;
	Seed = FMath::FRandRange(0.0f, 10.0f);
	if (!bDestroyWhenFinished)
	{
		// Decor: animation frames are 0.1 s or slower, so 30 Hz is plenty; a still, unlit sprite needs no tick.
		SetActorTickInterval(1.0f / 30.0f);
		if (Frames.Num() <= 1 && LightIntensity <= 0.0f)
		{
			SetActorTickEnabled(false);
		}
	}
	if (!SpriteMID)
	{
		SetupSprite();
	}
}

void ACISpriteActor::SetupSprite()
{
	if (Frames.Num() == 0 || !Frames[0])
	{
		return;
	}
	if (!SpriteMID)
	{
		UMaterialInterface* Base = CIAssets::SpriteMaterial();
		if (!Base)
		{
			return;
		}
		SpriteMID = UMaterialInstanceDynamic::Create(Base, this);
	}

	const FVector2D TS = CIAssets::TexSize(Frames[0]);
	const float Aspect = TS.X / TS.Y;

	FMaterialSpriteElement Element;
	Element.Material = SpriteMID;
	Element.bSizeIsInScreenSpace = false;
	// The engine takes half extents. Standing sprites use 3/4 of the height and rest on the floor: the same visible height as
	// before v0.11, when they were drawn twice as big with the lowest quarter under the ground.
	const float Half = bStandOnGround ? CIAssets::StandingHalfHeight(WorldSize) : WorldSize;
	CIAssets::SetBillboardSize(Element, Half * Aspect, Half);
	Billboard->SetElements({ Element });
	Billboard->SetRelativeLocation(FVector(0.0f, 0.0f, bStandOnGround ? Half : 0.0f));

	const bool bLit = LightIntensity > 0.0f;
	Light->SetVisibility(bLit);
	Light->SetIntensity(LightIntensity);
	Light->SetLightColor(LightColor);
	Light->SetRelativeLocation(FVector(0.0f, 0.0f, bStandOnGround ? WorldSize * 0.7f : 0.0f));
	Light->SetAttenuationRadius(LightRadius);
	// Lights far from the player cost lighting and Lumen time for nothing: fade them out with distance.
	Light->MaxDrawDistance = FMath::Max(3500.0f, LightRadius * 5.0f);
	Light->MaxDistanceFadeRange = 900.0f;

	if (bBlocking)
	{
		const float BlockHalf = FMath::Max(BlockRadius + 1.0f, WorldSize * 0.5f);
		Blocker->SetCapsuleSize(BlockRadius, BlockHalf);
		Blocker->SetRelativeLocation(FVector(0.0f, 0.0f, bStandOnGround ? BlockHalf : 0.0f));
		Blocker->SetCollisionProfileName(TEXT("BlockAll"));
		Blocker->SetCanEverAffectNavigation(true);
	}
	else
	{
		Blocker->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}

	ShowFrame(0);
}

void ACISpriteActor::ShowFrame(int32 Index)
{
	if (!SpriteMID || !Frames.IsValidIndex(Index) || Index == ShownFrame)
	{
		return;
	}
	SpriteMID->SetTextureParameterValue(CIAssets::SpriteParam(), Frames[Index]);
	ShownFrame = Index;
}

void ACISpriteActor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (Frames.Num() == 0)
	{
		return;
	}
	Elapsed += DeltaSeconds;
	int32 Index = FrameTime > 0.0f ? FMath::FloorToInt(Elapsed / FrameTime) : 0;
	if (Index >= Frames.Num())
	{
		if (bLoop)
		{
			Index = Index % Frames.Num();
		}
		else if (bDestroyWhenFinished)
		{
			Destroy();
			return;
		}
		else
		{
			Index = Frames.Num() - 1;
		}
	}
	ShowFrame(Index);

	// Flickering changes the light every frame, which re-uploads it to the renderer: only do it when it can be seen.
	if (LightIntensity > 0.0f && (bDestroyWhenFinished || WasRecentlyRendered(0.25f)))
	{
		const float Fade = bDestroyWhenFinished ? FMath::Clamp(1.0f - Elapsed / (FrameTime * Frames.Num()), 0.0f, 1.0f) : 1.0f;
		const float Wobble = FMath::Sin(Elapsed * 13.0f + Seed) * FMath::Sin(Elapsed * 7.3f + Seed * 2.0f) * 0.6f
			+ FMath::Sin(Elapsed * 23.0f + Seed * 3.0f) * 0.4f;
		Light->SetIntensity(LightIntensity * Fade * FMath::Max(0.1f, 1.0f - Flicker + Flicker * (0.5f + 0.5f * Wobble)));
	}
}
