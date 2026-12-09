#include "CIPickup.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "CIHealthComponent.h"
#include "CIPlayerController.h"
#include "CIWeaponComponent.h"
#include "Components/MaterialBillboardComponent.h"
#include "Components/SphereComponent.h"
#include "Engine/Texture2D.h"
#include "GameFramework/Pawn.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Components/AudioComponent.h"
#include "Kismet/GameplayStatics.h"
#include "Sound/SoundAttenuation.h"

namespace
{
	const TCHAR* TextureFor(ECIPickupType Type)
	{
		switch (Type)
		{
		case ECIPickupType::Health:
		case ECIPickupType::BigHealth: return TEXT("T_Pickup_Health");
		case ECIPickupType::Armor:
		case ECIPickupType::BigArmor: return TEXT("T_Pickup_Armor");
		case ECIPickupType::Bullets: return TEXT("T_Pickup_Bullets");
		case ECIPickupType::Shells: return TEXT("T_Pickup_Shells");
		case ECIPickupType::Cells: return TEXT("T_Pickup_Cells");
		case ECIPickupType::Shotgun: return TEXT("T_Pickup_Shotgun");
		case ECIPickupType::MachineGun: return TEXT("T_Pickup_MachineGun");
		case ECIPickupType::Plasma: return TEXT("T_Pickup_Plasma");
		case ECIPickupType::Pistol: return TEXT("T_Pickup_Pistol");
		}
		return TEXT("T_Pickup_Health");
	}

	const TCHAR* SoundFor(ECIPickupType Type)
	{
		switch (Type)
		{
		case ECIPickupType::Health:
		case ECIPickupType::BigHealth: return TEXT("S_Pickup_Health");
		case ECIPickupType::Armor:
		case ECIPickupType::BigArmor: return TEXT("S_Pickup_Armor");
		case ECIPickupType::Shotgun: return TEXT("S_Pickup_Shotgun");
		case ECIPickupType::MachineGun: return TEXT("S_Pickup_MachineGun");
		case ECIPickupType::Plasma: return TEXT("S_Pickup_Plasma");
		case ECIPickupType::Pistol: return TEXT("S_Pickup_Pistol");
		default: return TEXT("S_Pickup_Ammo");
		}
	}

	/** Looping hum that tells the player a weapon is lying nearby. */
	const TCHAR* HumFor(ECIPickupType Type)
	{
		switch (Type)
		{
		case ECIPickupType::Shotgun: return TEXT("S_Hum_Shotgun");
		case ECIPickupType::MachineGun: return TEXT("S_Hum_MachineGun");
		case ECIPickupType::Plasma: return TEXT("S_Hum_Plasma");
		default: return nullptr;
		}
	}

	USoundAttenuation* HumAttenuation()
	{
		static USoundAttenuation* Att = nullptr;
		if (!Att)
		{
			Att = NewObject<USoundAttenuation>(GetTransientPackage(), TEXT("CIHumAttenuation"));
			Att->AddToRoot();
			Att->Attenuation.bAttenuate = true;
			Att->Attenuation.bSpatialize = true;
			Att->Attenuation.AttenuationShape = EAttenuationShape::Sphere;
			Att->Attenuation.AttenuationShapeExtents = FVector(150.0f, 0.0f, 0.0f);
			Att->Attenuation.FalloffDistance = 1100.0f;
		}
		return Att;
	}

	bool IsBig(ECIPickupType Type)
	{
		return Type == ECIPickupType::BigHealth || Type == ECIPickupType::BigArmor;
	}
}

ACIPickup::ACIPickup()
{
	PrimaryActorTick.bCanEverTick = true;

	Trigger = CreateDefaultSubobject<USphereComponent>(TEXT("Trigger"));
	Trigger->InitSphereRadius(70.0f);
	Trigger->SetCollisionProfileName(TEXT("OverlapAllDynamic"));
	Trigger->SetGenerateOverlapEvents(true);
	SetRootComponent(Trigger);

	Sprite = CreateDefaultSubobject<UMaterialBillboardComponent>(TEXT("Sprite"));
	Sprite->SetupAttachment(Trigger);
	Sprite->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Sprite->CastShadow = false;
}

void ACIPickup::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	SpriteMID = nullptr;
	SetupSprite();
}

void ACIPickup::BeginPlay()
{
	Super::BeginPlay();
	if (!SpriteMID)
	{
		SetupSprite();
	}
	Trigger->OnComponentBeginOverlap.AddDynamic(this, &ACIPickup::OnOverlap);
	BaseZ = Sprite->GetRelativeLocation().Z;
	Phase = FMath::FRandRange(0.0f, 6.28f);

	if (const TCHAR* HumName = HumFor(Type))
	{
		if (USoundBase* HumSound = CIAssets::Sound(HumName))
		{
			Hum = UGameplayStatics::SpawnSoundAttached(HumSound, Trigger, NAME_None, FVector::ZeroVector,
				EAttachLocation::KeepRelativeOffset, true, 0.8f * UCIGameSettings::Get()->SfxMultiplier(), 1.0f, 0.0f, HumAttenuation());
		}
	}
}

void ACIPickup::SetupSprite()
{
	UTexture2D* Tex = CIAssets::Texture(TEXT("Pickups"), TextureFor(Type));
	UMaterialInterface* Base = CIAssets::SpriteMaterial();
	if (!Tex || !Base)
	{
		return;
	}
	SpriteMID = UMaterialInstanceDynamic::Create(Base, this);
	SpriteMID->SetTextureParameterValue(CIAssets::SpriteParam(), Tex);

	const float Height = IsBig(Type) ? 72.0f : 48.0f;
	const float Aspect = Tex->GetSizeY() > 0 ? float(Tex->GetSizeX()) / float(Tex->GetSizeY()) : 1.0f;
	FMaterialSpriteElement Element;
	Element.Material = SpriteMID;
	Element.bSizeIsInScreenSpace = false;
	Element.BaseSizeX = Height * Aspect;
	Element.BaseSizeY = Height;
	Sprite->SetElements({ Element });
	Sprite->SetRelativeLocation(FVector(0.0f, 0.0f, Height * 0.5f - 30.0f));
}

void ACIPickup::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	Phase += DeltaSeconds * 3.0f;
	FVector Loc = Sprite->GetRelativeLocation();
	Loc.Z = BaseZ + FMath::Sin(Phase) * 6.0f;
	Sprite->SetRelativeLocation(Loc);
}

bool ACIPickup::TryApply(APawn* Pawn, FText& OutMessage) const
{
	UCIHealthComponent* Health = Pawn->FindComponentByClass<UCIHealthComponent>();
	UCIWeaponComponent* Weapons = Pawn->FindComponentByClass<UCIWeaponComponent>();

	switch (Type)
	{
	case ECIPickupType::Health:
		OutMessage = FText::FromString(TEXT("\u0130ksir al\u0131nd\u0131"));
		return Health && Health->Heal(AmountOr(25), 100.0f);
	case ECIPickupType::BigHealth:
		OutMessage = FText::FromString(TEXT("B\u00FCy\u00FCk iksir al\u0131nd\u0131"));
		return Health && Health->Heal(AmountOr(100), 200.0f);
	case ECIPickupType::Armor:
		OutMessage = FText::FromString(TEXT("Z\u0131rh al\u0131nd\u0131"));
		return Health && Health->AddArmor(AmountOr(50), 100.0f);
	case ECIPickupType::BigArmor:
		OutMessage = FText::FromString(TEXT("A\u011F\u0131r z\u0131rh al\u0131nd\u0131"));
		return Health && Health->AddArmor(AmountOr(100), 200.0f);
	case ECIPickupType::Bullets:
		OutMessage = FText::FromString(TEXT("Mermi kutusu al\u0131nd\u0131"));
		return Weapons && Weapons->GiveAmmo(ECIAmmoType::Bullets, AmountOr(20));
	case ECIPickupType::Shells:
		OutMessage = FText::FromString(TEXT("Fi\u015Fek kutusu al\u0131nd\u0131"));
		return Weapons && Weapons->GiveAmmo(ECIAmmoType::Shells, AmountOr(8));
	case ECIPickupType::Cells:
		OutMessage = FText::FromString(TEXT("Enerji h\u00FCcresi al\u0131nd\u0131"));
		return Weapons && Weapons->GiveAmmo(ECIAmmoType::Cells, AmountOr(40));
	case ECIPickupType::Shotgun:
		OutMessage = FText::FromString(TEXT("Kesik namlu al\u0131nd\u0131!"));
		return Weapons && Weapons->GiveWeapon(UCIWeaponComponent::WShotgun, AmountOr(8));
	case ECIPickupType::MachineGun:
		OutMessage = FText::FromString(TEXT("Makineli al\u0131nd\u0131!"));
		return Weapons && Weapons->GiveWeapon(UCIWeaponComponent::WMachineGun, AmountOr(40));
	case ECIPickupType::Plasma:
		OutMessage = FText::FromString(TEXT("Plazma topu al\u0131nd\u0131!"));
		return Weapons && Weapons->GiveWeapon(UCIWeaponComponent::WPlasma, AmountOr(40));
	case ECIPickupType::Pistol:
		OutMessage = FText::FromString(TEXT("Tabanca al\u0131nd\u0131"));
		return Weapons && Weapons->GiveWeapon(UCIWeaponComponent::WPistol, AmountOr(12));
	}
	return false;
}

void ACIPickup::OnOverlap(UPrimitiveComponent* OverlappedComponent, AActor* OtherActor, UPrimitiveComponent* OtherComp,
	int32 OtherBodyIndex, bool bFromSweep, const FHitResult& SweepResult)
{
	APawn* Pawn = Cast<APawn>(OtherActor);
	if (!Pawn || !Pawn->IsPlayerControlled() || IsActorBeingDestroyed())
	{
		return;
	}
	FText Message;
	if (!TryApply(Pawn, Message))
	{
		return;
	}
	if (Hum)
	{
		Hum->Stop();
	}
	USoundBase* Sound = CIAssets::Sound(SoundFor(Type));
	FCIAudio::Play2D(this, Sound ? Sound : CIAssets::Sound(TEXT("S_Pickup_Weapon")));
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(Pawn->GetController()))
	{
		PC->ShowMessage(Message);
	}
	Destroy();
}
