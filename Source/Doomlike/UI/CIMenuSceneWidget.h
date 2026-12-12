#pragma once

#include "CoreMinimal.h"
#include "UI/CIWidgetBase.h"
#include "CIMenuSceneWidget.generated.h"

class UImage;

/**
 * The title screen's animated winter scene on its own (sky, aurora, stars, moon, mountains, castle with
 * flickering windows, drifting fog, snow, mouse parallax), used behind the chapter review screen.
 */
UCLASS()
class DOOMLIKE_API UCIMenuSceneWidget : public UCIWidgetBase
{
	GENERATED_BODY()

protected:
	virtual void BuildWidget(UCanvasPanel* Root) override;
	virtual void NativeTick(const FGeometry& MyGeometry, float InDeltaTime) override;

private:
	struct FLayer
	{
		TObjectPtr<UImage> Image;
		float Parallax = 0.0f;
		float Drift = 0.0f;
	};
	TArray<FLayer> Layers;

	UPROPERTY(Transient) TArray<TObjectPtr<UImage>> Stars;
	UPROPERTY(Transient) TArray<TObjectPtr<UImage>> Flakes;
	UPROPERTY(Transient) TObjectPtr<UImage> WindowsLayer;
	UPROPERTY(Transient) TObjectPtr<UImage> AuroraLayer;
	UPROPERTY(Transient) TObjectPtr<UImage> MoonImage;
	TArray<FVector4> FlakeState;
	FVector2D Smoothed = FVector2D::ZeroVector;
	float Time = 0.0f;
};
