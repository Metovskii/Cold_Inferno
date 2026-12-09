#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CISpriteActor.generated.h"

class UMaterialBillboardComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UTexture2D;

/**
 * Camera-facing animated sprite. Used for decorations placed in levels (braziers, candles, banners)
 * and for one-shot effects spawned at runtime (impacts, plasma bursts).
 */
UCLASS()
class DOOMLIKE_API ACISpriteActor : public AActor
{
	GENERATED_BODY()

public:
	ACISpriteActor();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sprite")
	TArray<TObjectPtr<UTexture2D>> Frames;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sprite")
	float FrameTime = 0.12f;

	/** Height of the sprite in world units; width follows the texture's aspect ratio. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sprite")
	float WorldSize = 96.0f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sprite")
	bool bLoop = true;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sprite")
	bool bDestroyWhenFinished = false;

	/** Raise the sprite by half its height so the actor's origin sits on the floor. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sprite")
	bool bStandOnGround = true;

	/** Intensity 0 = no light. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sprite")
	FLinearColor LightColor = FLinearColor(0.3f, 0.9f, 1.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Sprite")
	float LightIntensity = 0.0f;

	/** Spawns a one-shot effect that plays once and removes itself. */
	static ACISpriteActor* SpawnFX(UWorld* World, const FVector& Location, const TArray<UTexture2D*>& InFrames,
		float InFrameTime, float InWorldSize, FLinearColor InLightColor = FLinearColor::Black, float InLightIntensity = 0.0f);

	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	UPROPERTY(VisibleAnywhere, Category = "Sprite")
	TObjectPtr<USceneComponent> Root;

	UPROPERTY(VisibleAnywhere, Category = "Sprite")
	TObjectPtr<UMaterialBillboardComponent> Billboard;

	UPROPERTY(VisibleAnywhere, Category = "Sprite")
	TObjectPtr<UPointLightComponent> Light;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> SpriteMID;

private:
	void SetupSprite();
	void ShowFrame(int32 Index);

	float Elapsed = 0.0f;
	int32 ShownFrame = -1;
};
