#include "CIInteractable.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "CIPlayerController.h"
#include "Components/MaterialBillboardComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SphereComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

// ------------------------------------------------------------------ door

ACIDoor::ACIDoor()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.bStartWithTickEnabled = false;
	Mesh = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Mesh"));
	SetRootComponent(Mesh);
	Mesh->SetMobility(EComponentMobility::Movable);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
	if (Cube.Succeeded())
	{
		Mesh->SetStaticMesh(Cube.Object);
	}
}

void ACIDoor::BeginPlay()
{
	Super::BeginPlay();
	ClosedLocation = GetActorLocation();
}

void ACIDoor::Open()
{
	if (bOpening)
	{
		return;
	}
	bOpening = true;
	SetActorTickEnabled(true);
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Door_Open")), GetActorLocation(), 1.0f, 0.8f);
}

void ACIDoor::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Progress = FMath::Min(1.0f, Progress + DeltaSeconds / FMath::Max(0.1f, OpenTime));
	const float Eased = 1.0f - FMath::Square(1.0f - Progress);
	SetActorLocation(ClosedLocation + OpenOffset * Eased);
	if (Progress >= 1.0f)
	{
		SetActorTickEnabled(false);
		Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		SetActorHiddenInGame(true);
	}
}

// ------------------------------------------------------------------ rune switch

ACISwitch::ACISwitch()
{
	PrimaryActorTick.bCanEverTick = true;
	Prompt = FText::FromString(TEXT("Rün taşına dokun"));

	Collision = CreateDefaultSubobject<USphereComponent>(TEXT("Collision"));
	Collision->InitSphereRadius(55.0f);
	Collision->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	SetRootComponent(Collision);

	Sprite = CreateDefaultSubobject<UMaterialBillboardComponent>(TEXT("Sprite"));
	Sprite->SetupAttachment(Collision);
	Sprite->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sprite->CastShadow = false;

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Collision);
	Light->SetRelativeLocation(FVector(0.0f, 0.0f, 60.0f));
	Light->SetLightColor(FLinearColor(0.3f, 0.6f, 0.8f));
	Light->SetIntensity(1500.0f);
	Light->SetAttenuationRadius(500.0f);
	Light->SetCastShadows(false);
}

void ACISwitch::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	SpriteMID = nullptr;
	ShowRune(bUsed);
}

void ACISwitch::BeginPlay()
{
	Super::BeginPlay();
	ShowRune(false);
}

void ACISwitch::ShowRune(bool bOn)
{
	UTexture2D* Tex = CIAssets::Texture(TEXT("Decor"), bOn ? TEXT("T_Rune_On") : TEXT("T_Rune_Off"));
	UMaterialInterface* Base = CIAssets::SpriteMaterial();
	if (!Tex || !Base)
	{
		return;
	}
	if (!SpriteMID)
	{
		SpriteMID = UMaterialInstanceDynamic::Create(Base, this);
		const float Aspect = Tex->GetSizeY() > 0 ? float(Tex->GetSizeX()) / Tex->GetSizeY() : 1.0f;
		FMaterialSpriteElement Element;
		Element.Material = SpriteMID;
		Element.bSizeIsInScreenSpace = false;
		Element.BaseSizeX = SpriteHeight * Aspect;
		Element.BaseSizeY = SpriteHeight;
		Sprite->SetElements({ Element });
		Sprite->SetRelativeLocation(FVector(0.0f, 0.0f, SpriteHeight * 0.5f - 55.0f));
	}
	SpriteMID->SetTextureParameterValue(CIAssets::SpriteParam(), Tex);
}

void ACISwitch::Interact(APawn* User)
{
	if (bUsed)
	{
		return;
	}
	bUsed = true;
	ShowRune(true);
	Light->SetLightColor(FLinearColor(0.5f, 1.0f, 1.0f));
	Light->SetIntensity(8000.0f);
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Rune_Activate")), GetActorLocation(), 1.0f, 1.0f);
	for (ACIDoor* Door : Doors)
	{
		if (Door)
		{
			Door->Open();
		}
	}
	if (ACIPlayerController* PC = User ? Cast<ACIPlayerController>(User->GetController()) : nullptr)
	{
		PC->ShowMessage(UseMessage);
	}
}

void ACISwitch::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Elapsed += DeltaSeconds;
	// Unused runes pulse softly so the player notices them.
	Light->SetIntensity(bUsed ? 8000.0f + FMath::Sin(Elapsed * 3.0f) * 1500.0f : 1200.0f + FMath::Sin(Elapsed * 2.0f) * 900.0f);
}
