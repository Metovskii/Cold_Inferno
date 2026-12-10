#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CIInteractable.generated.h"

class USphereComponent;
class UMaterialBillboardComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

/** Anything the player can use with E while looking at it. */
UCLASS(Abstract)
class DOOMLIKE_API ACIInteractable : public AActor
{
	GENERATED_BODY()

public:
	/** Shown under the crosshair, e.g. "Run tasina dokun". */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Interaction")
	FText Prompt = FText::FromString(TEXT("Kullan"));

	virtual bool CanInteract() const { return true; }
	virtual void Interact(APawn* User) {}
};

/** Stone slab (or anything) that slides away when opened. Used for the secret room. */
UCLASS()
class DOOMLIKE_API ACIDoor : public AActor
{
	GENERATED_BODY()

public:
	ACIDoor();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Door")
	TObjectPtr<UStaticMeshComponent> Mesh;

	/** How far the door moves when it opens (world units). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	FVector OpenOffset = FVector(0.0f, 0.0f, -520.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Door")
	float OpenTime = 2.0f;

	UFUNCTION(BlueprintCallable, Category = "Door")
	void Open();

	bool IsOpen() const { return bOpening; }

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

private:
	FVector ClosedLocation;
	float Progress = 0.0f;
	bool bOpening = false;
};

/** Rune stone: press E to light it and open the linked doors. */
UCLASS()
class DOOMLIKE_API ACISwitch : public ACIInteractable
{
	GENERATED_BODY()

public:
	ACISwitch();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Switch")
	TArray<TObjectPtr<ACIDoor>> Doors;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Switch")
	FText UseMessage = FText::FromString(TEXT("Uzakta bir taş kapı kayarak açıldı..."));

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Switch")
	float SpriteHeight = 120.0f;

	virtual bool CanInteract() const override { return !bUsed; }
	virtual void Interact(APawn* User) override;
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Switch")
	TObjectPtr<USphereComponent> Collision;

	UPROPERTY(VisibleAnywhere, Category = "Switch")
	TObjectPtr<UMaterialBillboardComponent> Sprite;

	UPROPERTY(VisibleAnywhere, Category = "Switch")
	TObjectPtr<UPointLightComponent> Light;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> SpriteMID;

private:
	void ShowRune(bool bOn);
	bool bUsed = false;
	float Elapsed = 0.0f;
};
