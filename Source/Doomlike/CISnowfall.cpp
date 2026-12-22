#include "CISnowfall.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Materials/MaterialInterface.h"
#include "UObject/ConstructorHelpers.h"

ACISnowfall::ACISnowfall()
{
	PrimaryActorTick.bCanEverTick = true;
	Flakes = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Flakes"));
	SetRootComponent(Flakes);
	Flakes->SetMobility(EComponentMobility::Movable);
	Flakes->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Flakes->SetCastShadow(false);
	Flakes->SetCanEverAffectNavigation(false);
	Flakes->SetGenerateOverlapEvents(false);
	static ConstructorHelpers::FObjectFinder<UStaticMesh> Plane(TEXT("/Engine/BasicShapes/Plane.Plane"));
	if (Plane.Succeeded())
	{
		Flakes->SetStaticMesh(Plane.Object);
	}
}

void ACISnowfall::BeginPlay()
{
	Super::BeginPlay();
	if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, *MaterialPath))
	{
		Flakes->SetMaterial(0, Mat);
	}
	Flakes->SetAbsolute(true, true, true);
	Offsets.SetNum(FlakeCount);
	Speeds.SetNum(FlakeCount);
	Phases.SetNum(FlakeCount);
	Transforms.SetNum(FlakeCount);
	for (int32 i = 0; i < FlakeCount; ++i)
	{
		Offsets[i] = FVector(FMath::FRandRange(-Extent.X, Extent.X), FMath::FRandRange(-Extent.Y, Extent.Y), FMath::FRandRange(-Extent.Z, Extent.Z));
		Speeds[i] = FMath::FRandRange(0.6f, 1.4f);
		Phases[i] = FMath::FRandRange(0.0f, 2.0f * PI);
		const float Scale = FlakeSize / 100.0f * FMath::FRandRange(0.6f, 1.5f);
		Transforms[i] = FTransform(FQuat::Identity, GetActorLocation() + Offsets[i], FVector(Scale));
	}
	Flakes->ClearInstances();
	Flakes->AddInstances(Transforms, false, true);
}

void ACISnowfall::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const APlayerController* PC = GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->PlayerCameraManager || Offsets.Num() == 0)
	{
		return;
	}
	Elapsed += DeltaSeconds;
	const FVector Cam = PC->PlayerCameraManager->GetCameraLocation();
	if (bStopUnderRoof)
	{
		const bool bRoof = GetWorld()->LineTraceTestByChannel(Cam, Cam + FVector(0.0f, 0.0f, 3000.0f), ECC_WorldStatic,
			FCollisionQueryParams(SCENE_QUERY_STAT(CISnowRoof), false, PC->GetPawn()));
		Flakes->SetVisibility(!bRoof);
		if (bRoof)
		{
			return;
		}
	}
	// The flake planes face the camera (their +Z points back along the view).
	const FQuat Facing = FRotationMatrix::MakeFromZ(-PC->PlayerCameraManager->GetCameraRotation().Vector()).ToQuat();
	const FVector Size = Extent * 2.0f;
	if (!bPlaced)
	{
		// Offsets become world positions around the first camera position.
		bPlaced = true;
		for (FVector& O : Offsets) { O += Cam; }
	}
	for (int32 i = 0; i < Offsets.Num(); ++i)
	{
		FVector& P = Offsets[i];
		P.Z -= FallSpeed * Speeds[i] * DeltaSeconds;
		P += Wind * DeltaSeconds;
		// Wrap inside a box centred on the camera, so walking around never runs out of snow.
		const FVector Rel = P - Cam;
		if (FMath::Abs(Rel.X) > Extent.X) { P.X -= FMath::Sign(Rel.X) * Size.X; }
		if (FMath::Abs(Rel.Y) > Extent.Y) { P.Y -= FMath::Sign(Rel.Y) * Size.Y; }
		if (Rel.Z < -Extent.Z) { P.Z += Size.Z; }
		if (Rel.Z > Extent.Z) { P.Z -= Size.Z; }
		const FVector Swirl(FMath::Sin(Elapsed * 1.3f + Phases[i]) * 22.0f, FMath::Cos(Elapsed * 1.1f + Phases[i]) * 22.0f, 0.0f);
		Transforms[i].SetLocation(P + Swirl);
		Transforms[i].SetRotation(Facing);
	}
	Flakes->BatchUpdateInstancesTransforms(0, Transforms, true, true, true);
}
