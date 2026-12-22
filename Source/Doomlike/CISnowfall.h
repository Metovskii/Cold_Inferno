#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "CISnowfall.generated.h"

class UInstancedStaticMeshComponent;

/**
 * Snow (or drifting ash/embers) that falls around the player's camera: a box of small flakes that follows
 * the view and wraps around, so it looks endless at a fixed cost. Flakes always face the camera.
 */
UCLASS()
class DOOMLIKE_API ACISnowfall : public AActor
{
	GENERATED_BODY()

public:
	ACISnowfall();

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Snow")
	int32 FlakeCount = 1400;

	/** Half size of the box of flakes around the camera. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Snow")
	FVector Extent = FVector(2600.0f, 2600.0f, 1300.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Snow")
	float FallSpeed = 170.0f;

	/** Sideways drift (wind), units per second. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Snow")
	FVector Wind = FVector(60.0f, 25.0f, 0.0f);

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Snow")
	float FlakeSize = 7.0f;

	/** Material path; the default is the soft white flake made by the setup script. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Snow")
	FString MaterialPath = TEXT("/Game/ColdInferno/Materials/M_CI_Snow.M_CI_Snow");

	virtual void Tick(float DeltaSeconds) override;

protected:
	virtual void BeginPlay() override;

	/** No snow while the camera is under a roof (levels that lead from the open into halls). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Snow")
	bool bStopUnderRoof = false;

	UPROPERTY(VisibleAnywhere, Category = "Snow")
	TObjectPtr<UInstancedStaticMeshComponent> Flakes;

private:
	TArray<FVector> Offsets;
	TArray<float> Speeds;
	TArray<float> Phases;
	TArray<FTransform> Transforms;
	float Elapsed = 0.0f;
	bool bPlaced = false;
};
