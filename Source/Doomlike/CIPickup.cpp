#include "CIPickup.h"
#include "CIRun.h"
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
		case ECIPickupType::Belt: return TEXT("T_Pickup_Belt");
		case ECIPickupType::Cryo: return TEXT("T_Pickup_Cryo");
		case ECIPickupType::KeyRed: return TEXT("T_Pickup_KeyRed");
		case ECIPickupType::KeyBlue: return TEXT("T_Pickup_KeyBlue");
		case ECIPickupType::AbilityNova: return TEXT("T_Pickup_AbilityNova");
		case ECIPickupType::AbilityDash: return TEXT("T_Pickup_AbilityDash");
		case ECIPickupType::AbilityMeteor: return TEXT("T_Pickup_AbilityMeteor");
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
		case ECIPickupType::Cryo: return TEXT("S_Pickup_Cryo");
		case ECIPickupType::KeyRed:
		case ECIPickupType::KeyBlue: return TEXT("S_Key_Pickup");
		case ECIPickupType::AbilityNova:
		case ECIPickupType::AbilityDash:
		case ECIPickupType::AbilityMeteor: return TEXT("S_Ability_Get");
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
		case ECIPickupType::Cryo: return TEXT("S_Hum_Cryo");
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
		return Type == ECIPickupType::BigHealth || Type == ECIPickupType::BigArmor || Type >= ECIPickupType::AbilityNova;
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

	const FVector2D TS = CIAssets::TexSize(Tex);
	const float Aspect = TS.X / TS.Y;
	float Height = Type >= ECIPickupType::AbilityNova ? 110.0f : IsBig(Type) ? 72.0f : (Type == ECIPickupType::Health && Amount > 0 && Amount <= 10 ? 30.0f : 48.0f);
	if (Type == ECIPickupType::KeyRed || Type == ECIPickupType::KeyBlue)
	{
		Height = 44.0f;
	}
	if (HumFor(Type) || Type == ECIPickupType::Pistol)
	{
		// Weapon art is wide: size it by width so a shotgun on the floor is not taller than the player's knee.
		const float Width = Type == ECIPickupType::Pistol ? 40.0f : 58.0f;
		Height = Width / FMath::Max(Aspect, 0.1f);
	}
	FMaterialSpriteElement Element;
	Element.Material = SpriteMID;
	Element.bSizeIsInScreenSpace = false;
	const float Half = CIAssets::StandingHalfHeight(Height);
	CIAssets::SetBillboardSize(Element, Half * Aspect, Half);
	Sprite->SetElements({ Element });
	Sprite->SetRelativeLocation(FVector(0.0f, 0.0f, Half - 30.0f));
}

ACIPickup* ACIPickup::SpawnDrop(UWorld* World, ECIPickupType InType, const FVector& Location, int32 InAmount)
{
	if (!World)
	{
		return nullptr;
	}
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.bDeferConstruction = true;
	ACIPickup* Pickup = World->SpawnActor<ACIPickup>(ACIPickup::StaticClass(), Location, FRotator::ZeroRotator, Params);
	if (Pickup)
	{
		Pickup->Type = InType;
		Pickup->Amount = InAmount;
		Pickup->FinishSpawning(FTransform(Location));
		// Loot falls to the floor below (pickups stand 40 above the ground, like the placed ones).
		FHitResult Hit;
		FCollisionQueryParams Query(SCENE_QUERY_STAT(CIDropFloor), false, Pickup);
		FCollisionObjectQueryParams Objects(ECC_WorldStatic);
		const FVector From = Location + FVector(0.0f, 0.0f, 30.0f);
		if (World->LineTraceSingleByObjectType(Hit, From, From - FVector(0.0f, 0.0f, 30000.0f), Objects, Query))
		{
			const float FloorZ = Hit.ImpactPoint.Z + 40.0f;
			if (Location.Z > FloorZ + 15.0f)
			{
				Pickup->bFalling = true;
				Pickup->FallFloorZ = FloorZ;
				Pickup->FallSpeed = 0.0f;
			}
			else if (Location.Z < FloorZ - 15.0f && Location.Z > Hit.ImpactPoint.Z - 200.0f)
			{
				Pickup->SetActorLocation(FVector(Location.X, Location.Y, FloorZ));
			}
		}
	}
	return Pickup;
}

ECIPickupType ACIPickup::RandomDropType(const UObject* WorldContext, int32& OutAmount)
{
	// v0.10 balance (Tools/ci_balance.py): 75% ammo, 15% health, 10% armour. Before, 90% ammo flooded the
	// later chapters with ammo while health ran short.
	const float Roll = FMath::FRand();
	if (Roll >= 0.90f) { OutAmount = 15; return ECIPickupType::Armor; }
	if (Roll >= 0.75f) { OutAmount = 20; return ECIPickupType::Health; }

	// Weight each ammo type by how empty it is, counting only ammo for weapons the player owns.
	float WBullets = 1.0f, WShells = 0.0f, WCells = 0.0f, WBelt = 0.0f;
	const APawn* Player = WorldContext ? UGameplayStatics::GetPlayerPawn(WorldContext, 0) : nullptr;
	if (const UCIWeaponComponent* Weapons = Player ? Player->FindComponentByClass<UCIWeaponComponent>() : nullptr)
	{
		auto Need = [Weapons](ECIAmmoType T)
		{
			const int32 Max = FMath::Max(1, Weapons->GetMaxAmmo(T));
			return 0.2f + 1.8f * (1.0f - FMath::Clamp(float(Weapons->GetAmmo(T)) / Max, 0.0f, 1.0f));
		};
		WBullets = Need(ECIAmmoType::Bullets) * 0.7f;
		WShells = Weapons->IsOwned(UCIWeaponComponent::WShotgun) ? Need(ECIAmmoType::Shells) : 0.0f;
		WBelt = Weapons->IsOwned(UCIWeaponComponent::WMachineGun) ? Need(ECIAmmoType::Belt) : 0.0f;
		WCells = Weapons->IsOwned(UCIWeaponComponent::WPlasma) ? Need(ECIAmmoType::Cells) * 0.7f : 0.0f;
	}
	else
	{
		WShells = 0.8f;
		WCells = 0.3f;
	}
	float Pick = FMath::FRand() * (WBullets + WShells + WBelt + WCells);
	if ((Pick -= WBullets) < 0.0f) { OutAmount = 24; return ECIPickupType::Bullets; }
	if ((Pick -= WShells) < 0.0f) { OutAmount = 5; return ECIPickupType::Shells; }
	if ((Pick -= WBelt) < 0.0f) { OutAmount = 30; return ECIPickupType::Belt; }
	OutAmount = 20;  // cells (v0.10.2: 12 -> 20 with the lighter plasma): the plasma deals the most damage per unit of ammo
	return ECIPickupType::Cells;
}

void ACIPickup::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (bFalling)
	{
		FallSpeed = FMath::Min(FallSpeed + 2600.0f * DeltaSeconds, 3000.0f);
		FVector Loc = GetActorLocation();
		Loc.Z = FMath::Max(FallFloorZ, Loc.Z - FallSpeed * DeltaSeconds);
		SetActorLocation(Loc);
		bFalling = Loc.Z > FallFloorZ;
	}
	// v0.10.1: overlap fires once on entry. A player who stood on it while full (health, ammo) got nothing when the
	// need came later without stepping off and back on; check again twice a second.
	NextRetry -= DeltaSeconds;
	if (NextRetry <= 0.0f && !IsActorBeingDestroyed())
	{
		NextRetry = 0.5f;
		APawn* Player = UGameplayStatics::GetPlayerPawn(this, 0);
		if (Player && Trigger->IsOverlappingActor(Player))
		{
			OnOverlap(Trigger, Player, nullptr, 0, false, FHitResult());
			if (IsActorBeingDestroyed())
			{
				return;
			}
		}
	}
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
		return Weapons && Weapons->GiveAmmo(ECIAmmoType::Bullets, AmountOr(25));
	case ECIPickupType::Shells:
		OutMessage = FText::FromString(TEXT("Fi\u015Fek kutusu al\u0131nd\u0131"));
		return Weapons && Weapons->GiveAmmo(ECIAmmoType::Shells, AmountOr(8));
	case ECIPickupType::Cells:
		OutMessage = FText::FromString(TEXT("Enerji h\u00FCcresi al\u0131nd\u0131"));
		// v0.10.2: plasma deals about half per cell now, so every cell source gives 1.6x (Tools/ci_balance.py CELL_X)
		return Weapons && Weapons->GiveAmmo(ECIAmmoType::Cells, FMath::RoundToInt(AmountOr(25) * 1.6f));
	case ECIPickupType::Shotgun:
		OutMessage = FText::FromString(TEXT("Kesik namlu al\u0131nd\u0131!"));
		return Weapons && Weapons->GiveWeapon(UCIWeaponComponent::WShotgun, AmountOr(8));
	case ECIPickupType::MachineGun:
		OutMessage = FText::FromString(TEXT("Makineli al\u0131nd\u0131!"));
		return Weapons && Weapons->GiveWeapon(UCIWeaponComponent::WMachineGun, AmountOr(80));
	case ECIPickupType::Plasma:
		OutMessage = FText::FromString(TEXT("Plazma topu al\u0131nd\u0131!"));
		return Weapons && Weapons->GiveWeapon(UCIWeaponComponent::WPlasma, FMath::RoundToInt(AmountOr(30) * 1.6f));
	case ECIPickupType::Pistol:
		OutMessage = FText::FromString(TEXT("Tabanca al\u0131nd\u0131"));
		return Weapons && Weapons->GiveWeapon(UCIWeaponComponent::WPistol, AmountOr(12));
	case ECIPickupType::Belt:
		OutMessage = FText::FromString(TEXT("Makineli \u015Feridi al\u0131nd\u0131"));
		return Weapons && Weapons->GiveAmmo(ECIAmmoType::Belt, AmountOr(60));
	case ECIPickupType::Cryo:
		OutMessage = FText::FromString(TEXT("Kriyo topu al\u0131nd\u0131! (5)  Dondur ve parampar\u00E7a et."));
		return Weapons && Weapons->GiveWeapon(UCIWeaponComponent::WCryo, FMath::RoundToInt(AmountOr(30) * 1.6f));
	case ECIPickupType::KeyRed:
	case ECIPickupType::KeyBlue:
	{
		ACIPlayerController* PC = Cast<ACIPlayerController>(Pawn->GetController());
		const bool bRed = Type == ECIPickupType::KeyRed;
		OutMessage = FText::FromString(bRed ? TEXT("K\u0131rm\u0131z\u0131 anahtar al\u0131nd\u0131!") : TEXT("Mavi anahtar al\u0131nd\u0131!"));
		return PC && PC->GiveKey(bRed ? ECIKey::Red : ECIKey::Blue);
	}
	case ECIPickupType::AbilityNova:
	case ECIPickupType::AbilityDash:
	case ECIPickupType::AbilityMeteor:
	{
		const int32 Index = static_cast<int32>(Type) - static_cast<int32>(ECIPickupType::AbilityNova);
		if (FCIRun::HasAbility(Index))
		{
			return false;
		}
		FCIRun::UnlockAbility(Index);
		static const TCHAR* Help[] = {
			TEXT("YEN\u0130 YETENEK:  BUZ NOVASI  [Q]  \u00B7  \u00C7evrendeki her \u015Feyi dondurur"),
			TEXT("YEN\u0130 YETENEK:  \u00C7I\u011E H\u00DCCUMU  [F]  \u00B7  \u0130leri at\u0131l, yolundakileri ez"),
			TEXT("YEN\u0130 YETENEK:  BUZ METEORU  [R]  \u00B7  Ni\u015Fan ald\u0131\u011F\u0131n yere meteor d\u00FC\u015Fer") };
		OutMessage = FText::FromString(Help[Index]);
		ACIPlayerController::ShakeAt(Pawn, Pawn->GetActorLocation(), 0.8f, 100.0f);
		return true;
	}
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
