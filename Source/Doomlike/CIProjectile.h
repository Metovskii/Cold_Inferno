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
	TObjectPtr<USoundBase> ExplodeSound;

private:
	float DirectDamage = 45.0f;
	float SplashDamage = 40.0f;
	float SplashRadius = 280.0f;
	float Elapsed = 0.0f;
	bool bExploded = false;
};
