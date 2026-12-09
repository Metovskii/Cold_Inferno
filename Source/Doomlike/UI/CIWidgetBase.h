#pragma once

#include "CoreMinimal.h"
#include "Blueprint/UserWidget.h"
#include "CIWidgetBase.generated.h"

class UButton;
class UCanvasPanel;
class UCanvasPanelSlot;
class UTextBlock;
class USizeBox;
class UWidget;

/** Cold Inferno palette shared by HUD and menus. */
namespace CIColors
{
	inline FLinearColor Ice() { return FLinearColor(0.70f, 0.95f, 1.00f); }
	inline FLinearColor Cyan() { return FLinearColor(0.15f, 0.85f, 1.00f); }
	inline FLinearColor Gold() { return FLinearColor(1.00f, 0.72f, 0.25f); }
	inline FLinearColor Dim() { return FLinearColor(0.25f, 0.32f, 0.38f); }
	inline FLinearColor Panel() { return FLinearColor(0.01f, 0.03f, 0.07f, 0.92f); }
	inline FLinearColor Button() { return FLinearColor(0.02f, 0.12f, 0.17f, 0.95f); }
	inline FLinearColor ButtonHover() { return FLinearColor(0.04f, 0.36f, 0.46f, 1.00f); }
	inline FLinearColor ButtonPressed() { return FLinearColor(0.10f, 0.60f, 0.75f, 1.00f); }
}

/**
 * Base for the code-built widgets (no Widget Blueprint needed).
 * Subclasses build their layout in BuildWidget(), which runs once before the Slate widget is created.
 */
UCLASS(Abstract)
class DOOMLIKE_API UCIWidgetBase : public UUserWidget
{
	GENERATED_BODY()

protected:
	virtual TSharedRef<SWidget> RebuildWidget() override;
	virtual void BuildWidget(UCanvasPanel* Root) {}

	UTextBlock* MakeText(const FText& Text, int32 Size, const FLinearColor& Color, bool bBold = true);

	/** Returns the sized wrapper to put in a layout; OutButton receives the button for click binding. */
	USizeBox* MakeButton(const FText& Label, UButton*& OutButton, float Width = 380.0f, int32 FontSize = 26);

	UCanvasPanelSlot* Place(UCanvasPanel* Root, UWidget* Widget, FVector2D Anchor, FVector2D Alignment, FVector2D Position);
	UCanvasPanelSlot* Fill(UCanvasPanel* Root, UWidget* Widget);

	UFUNCTION()
	void PlayHoverSound();

	void PlayClickSound();
	void PlayBackSound();

	UPROPERTY(Transient)
	TObjectPtr<UCanvasPanel> RootCanvas;
};
