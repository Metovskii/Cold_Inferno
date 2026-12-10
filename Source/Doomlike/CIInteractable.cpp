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
#include "CIArenaDirector.h"
#include "CISpriteActor.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/DamageType.h"
#include "Kismet/GameplayStatics.h"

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
	Prompt = FText::FromString(TEXT("R\u00FCn ta\u015F\u0131na dokun"));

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

// ------------------------------------------------------------------ locked doors

void ACIDoor::Interact(APawn* User)
{
	ACIPlayerController* PC = User ? Cast<ACIPlayerController>(User->GetController()) : nullptr;
	if (!PC || bOpening)
	{
		return;
	}
	const bool bRed = RequiredKey == ECIKey::Red;
	if (!PC->HasKey(RequiredKey))
	{
		FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Door_Locked")), GetActorLocation(), 1.0f, 1.0f);
		PC->ShowMessage(FText::FromString(bRed ? TEXT("K\u0131rm\u0131z\u0131 anahtar gerekli") : TEXT("Mavi anahtar gerekli")));
		return;
	}
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Door_Unlock")), GetActorLocation(), 1.0f, 1.0f);
	PC->ShowMessage(FText::FromString(bRed ? TEXT("K\u0131rm\u0131z\u0131 kap\u0131 a\u00E7\u0131ld\u0131") : TEXT("Mavi kap\u0131 a\u00E7\u0131ld\u0131")));
	Open();
}

// ------------------------------------------------------------------ explosive crystal

ACIExplosiveCrystal::ACIExplosiveCrystal()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UCapsuleComponent>(TEXT("Body"));
	Body->InitCapsuleSize(38.0f, 55.0f);
	Body->SetCollisionProfileName(TEXT("BlockAllDynamic"));
	Body->SetCanEverAffectNavigation(true);
	SetRootComponent(Body);

	Sprite = CreateDefaultSubobject<UMaterialBillboardComponent>(TEXT("Sprite"));
	Sprite->SetupAttachment(Body);
	Sprite->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sprite->CastShadow = false;

	Light = CreateDefaultSubobject<UPointLightComponent>(TEXT("Light"));
	Light->SetupAttachment(Body);
	Light->SetLightColor(FLinearColor(1.0f, 0.55f, 0.2f));
	Light->SetIntensity(2500.0f);
	Light->SetAttenuationRadius(450.0f);
	Light->SetCastShadows(false);
}

void ACIExplosiveCrystal::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	SpriteMID = nullptr;
	SetupSprite();
}

void ACIExplosiveCrystal::BeginPlay()
{
	Super::BeginPlay();
	if (!SpriteMID)
	{
		SetupSprite();
	}
	Elapsed = FMath::FRandRange(0.0f, 2.0f);
}

void ACIExplosiveCrystal::SetupSprite()
{
	UTexture2D* Tex = CIAssets::Texture(TEXT("Decor"), TEXT("T_ExplosiveCrystal_0"));
	UMaterialInterface* Base = CIAssets::SpriteMaterial();
	if (!Tex || !Base)
	{
		return;
	}
	SpriteMID = UMaterialInstanceDynamic::Create(Base, this);
	SpriteMID->SetTextureParameterValue(CIAssets::SpriteParam(), Tex);
	const float H = 120.0f;
	FMaterialSpriteElement Element;
	Element.Material = SpriteMID;
	Element.bSizeIsInScreenSpace = false;
	Element.BaseSizeX = H * Tex->GetSizeX() / FMath::Max(1, Tex->GetSizeY());
	Element.BaseSizeY = H;
	Sprite->SetElements({ Element });
	Sprite->SetRelativeLocation(FVector(0.0f, 0.0f, H * 0.5f - 55.0f));
}

void ACIExplosiveCrystal::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Elapsed += DeltaSeconds;
	const bool bPulse = FMath::Fmod(Elapsed, 1.2f) < 0.6f;
	if (SpriteMID)
	{
		SpriteMID->SetTextureParameterValue(CIAssets::SpriteParam(),
			CIAssets::Texture(TEXT("Decor"), bPulse ? TEXT("T_ExplosiveCrystal_1") : TEXT("T_ExplosiveCrystal_0")));
	}
	Light->SetIntensity(2000.0f + (bPulse ? 1500.0f : 0.0f));
}

float ACIExplosiveCrystal::TakeDamage(float DamageAmount, FDamageEvent const& DamageEvent, AController* EventInstigator, AActor* DamageCauser)
{
	const float Applied = Super::TakeDamage(DamageAmount, DamageEvent, EventInstigator, DamageCauser);
	if (bExploded || Applied <= 0.0f)
	{
		return Applied;
	}
	if (EventInstigator)
	{
		LastInstigator = EventInstigator;
	}
	Health -= Applied;
	if (Health <= 0.0f)
	{
		Explode(LastInstigator.Get());
	}
	return Applied;
}

void ACIExplosiveCrystal::Explode(AController* By)
{
	bExploded = true;
	const FVector Center = GetActorLocation();
	SetActorEnableCollision(false);
	SetActorHiddenInGame(true);

	TArray<AActor*> Ignore;
	Ignore.Add(this);
	// Visibility prevention: walls block the blast, so hiding behind cover works.
	UGameplayStatics::ApplyRadialDamageWithFalloff(this, Damage, Damage * 0.25f, Center, Radius * 0.35f, Radius, 1.0f,
		UDamageType::StaticClass(), Ignore, this, By, ECC_Visibility);

	ACISpriteActor::SpawnFX(GetWorld(), Center + FVector(0, 0, 30), CIAssets::Frames(TEXT("FX"), TEXT("T_IceBurst_"), 6), 0.06f, Radius * 0.9f,
		FLinearColor(0.5f, 0.9f, 1.0f), 30000.0f);
	ACISpriteActor::SpawnFX(GetWorld(), Center + FVector(0, 0, 50), CIAssets::Frames(TEXT("FX"), TEXT("T_EnemyBurst_"), 6), 0.07f, Radius * 0.6f,
		FLinearColor(1.0f, 0.6f, 0.2f), 0.0f);
	FCIAudio::PlayAt(this, CIAssets::Sound(TEXT("S_Crystal_Explode")), Center, 1.0f, FMath::FRandRange(0.92f, 1.06f));
	ACIPlayerController::ShakeAt(this, Center, 1.2f, Radius * 3.0f);
	SetLifeSpan(1.0f);
}

// ------------------------------------------------------------------ secret area

ACISecretArea::ACISecretArea()
{
	Volume = CreateDefaultSubobject<UBoxComponent>(TEXT("Volume"));
	Volume->SetBoxExtent(FVector(150.0f, 150.0f, 120.0f));
	Volume->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
	Volume->SetGenerateOverlapEvents(true);
	Volume->SetCanEverAffectNavigation(false);
	SetRootComponent(Volume);
}

void ACISecretArea::BeginPlay()
{
	Super::BeginPlay();
	bFound = ACIPlayerController::IsSecretFound(GetFName());
	Volume->OnComponentBeginOverlap.AddDynamic(this, &ACISecretArea::OnOverlap);
}

void ACISecretArea::OnOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
	int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	APawn* Pawn = Cast<APawn>(OtherActor);
	if (bFound || !Pawn || !Pawn->IsPlayerControlled())
	{
		return;
	}
	bFound = true;
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(Pawn->GetController()))
	{
		PC->FoundSecret(GetFName());
	}
}

// ------------------------------------------------------------------ arena trigger

ACIArenaTrigger::ACIArenaTrigger()
{
	Volume = CreateDefaultSubobject<UBoxComponent>(TEXT("Volume"));
	Volume->SetBoxExtent(FVector(250.0f, 250.0f, 150.0f));
	Volume->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
	Volume->SetGenerateOverlapEvents(true);
	Volume->SetCanEverAffectNavigation(false);
	SetRootComponent(Volume);
}

void ACIArenaTrigger::BeginPlay()
{
	Super::BeginPlay();
	Volume->OnComponentBeginOverlap.AddDynamic(this, &ACIArenaTrigger::OnOverlap);
}

void ACIArenaTrigger::OnOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
	int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	APawn* Pawn = Cast<APawn>(OtherActor);
	if (bUsed || !Pawn || !Pawn->IsPlayerControlled() || !Director)
	{
		return;
	}
	bUsed = true;
	Director->StartArena();
	if (!EnterMessage.IsEmpty())
	{
		if (ACIPlayerController* PC = Cast<ACIPlayerController>(Pawn->GetController()))
		{
			PC->ShowMessage(EnterMessage);
		}
	}
}
