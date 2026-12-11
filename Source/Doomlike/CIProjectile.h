#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CIProjectile.generated.h"

class USphereComponent;
class UProjectileMovementComponent;
class UMaterialBillboardComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UTexture2D;
class USoundBase;

/** Plasma ball: flies straight, deals direct damage to what it hits and splash damage around it. */
UCLASS()
class DOOMLIKE_API ACIProjectile : public AActor
{
	GENERATED_BODY()

public:
	ACIProjectile();

	void Launch(const FVector& Direction, float Speed, float InDirectDamage, float InSplashDamage, float InSplashRadius);

	/** Swaps the plasma look for another one (enemy fireballs). Call right after spawning. */
	/** Seconds a directly hit enemy is frozen (cryo cannon). */
	float FreezeSeconds = 0.0f;

	/** Steers toward Target (the Priestess's shadow orbs). */
	void SetHoming(USceneComponent* Target, float Acceleration);
	/** Falls like a thrown rock (the Colossus's boulders). */
	void SetGravity(float Scale);
	/** Longer life for slow projectiles. */
	void SetLife(float Seconds) { SetLifeSpan(Seconds); }

	void SetLook(const TArray<UTexture2D*>& InFrames, const TArray<UTexture2D*>& InBurstFrames, FLinearColor InColor, float InSize);

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	UFUNCTION()
	void OnHit(UPrimitiveComponent* HitComponent, AActor* OtherActor, UPrimitiveComponent* OtherComponent, FVector NormalImpulse, const FHitResult& Hit);

	void Explode(const FVector& Location, AActor* DirectTarget);

	UPROPERTY(VisibleAnywhere, Category = "Projectile")
	TObjectPtr<USphereComponent> Collision;

	UPROPERTY(VisibleAnywhere, Category = "Projectile")
	TObjectPtr<UProjectileMovementComponent> Movement;

	UPROPERTY(VisibleAnywhere, Category = "Projectile")
	TObjectPtr<UMaterialBillboardComponent> Sprite;

	UPROPERTY(VisibleAnywhere, Category = "Projectile")
	TObjectPtr<UPointLightComponent> Light;

	UPROPERTY(Transient)
	TObjectPtr<UMaterialInstanceDynamic> SpriteMID;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> Frames;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UTexture2D>> BurstFrames;

	UPROPERTY(Transient)
	TObjectPtr<USoundBase> ExplodeSound;

private:
	float DirectDamage = 45.0f;
	float SplashDamage = 40.0f;
	float SplashRadius = 280.0f;
	float Elapsed = 0.0f;
	bool bExploded = false;
	FLinearColor BurstColor = FLinearColor(0.3f, 0.9f, 1.0f);
	float BurstSize = 170.0f;
};
