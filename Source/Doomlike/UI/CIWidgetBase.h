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
class UBorder;
class UImage;
class UTexture2D;

/** Pixel-art 9-slice brushes for the UI (textures in Textures/UI, scaled up 3x so their pixels match the font). */
namespace CIBrush
{
	/** Box brush from T_UI_<Name>; Margin is in texture pixels. Falls back to a flat colour if the texture is missing. */
	DOOMLIKE_API FSlateBrush Box(const TCHAR* Name, float MarginPixels, const FLinearColor& Fallback, float Scale = 3.0f, float MarginYPixels = -1.0f);
	DOOMLIKE_API FSlateBrush Image(UTexture2D* Texture, float Scale = 3.0f);
}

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

	/** The label text of a button made by MakeButton. */
	static UTextBlock* ButtonText(UButton* Button);

	/** Framed panel (T_UI_Frame, or T_UI_FrameGold). */
	UBorder* MakeFrame(bool bGold = false, FMargin InPadding = FMargin(32.0f, 24.0f));
	/** Title on a ribbon (T_UI_Banner). */
	UWidget* MakeBanner(const FText& Text, int32 Size = 30, bool bGold = false);
	/** Ornamental divider line (T_UI_Divider). */
	UWidget* MakeDivider(float Width);
	/** Pixel icon from Textures/UI at Scale (nullptr if the texture is missing). */
	UImage* MakeIcon(const TCHAR* Name, float Scale = 3.0f, const FLinearColor& Tint = FLinearColor::White);

	UCanvasPanelSlot* Place(UCanvasPanel* Root, UWidget* Widget, FVector2D Anchor, FVector2D Alignment, FVector2D Position);
	UCanvasPanelSlot* Fill(UCanvasPanel* Root, UWidget* Widget);

	UFUNCTION()
	void PlayHoverSound();

	void PlayClickSound();
	void PlayBackSound();

	UPROPERTY(Transient)
	TObjectPtr<UCanvasPanel> RootCanvas;
};
