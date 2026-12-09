#include "UI/CIWidgetBase.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateTypes.h"

TSharedRef<SWidget> UCIWidgetBase::RebuildWidget()
{
	if (WidgetTree && !WidgetTree->RootWidget)
	{
		RootCanvas = WidgetTree->ConstructWidget<UCanvasPanel>(UCanvasPanel::StaticClass(), TEXT("Root"));
		WidgetTree->RootWidget = RootCanvas;
		BuildWidget(RootCanvas);
	}
	return Super::RebuildWidget();
}

UTextBlock* UCIWidgetBase::MakeText(const FText& Text, int32 Size, const FLinearColor& Color, bool bBold)
{
	UTextBlock* Block = WidgetTree->ConstructWidget<UTextBlock>(UTextBlock::StaticClass());
	Block->SetText(Text);
	Block->SetFont(FCoreStyle::GetDefaultFontStyle(bBold ? "Bold" : "Regular", Size));
	Block->SetColorAndOpacity(FSlateColor(Color));
	Block->SetShadowOffset(FVector2D(2.0f, 2.0f));
	Block->SetShadowColorAndOpacity(FLinearColor(0.0f, 0.0f, 0.0f, 0.8f));
	return Block;
}

USizeBox* UCIWidgetBase::MakeButton(const FText& Label, UButton*& OutButton, float Width, int32 FontSize)
{
	auto Flat = [](const FLinearColor& Color)
	{
		FSlateBrush Brush;
		Brush.DrawAs = ESlateBrushDrawType::Box;
		Brush.TintColor = FSlateColor(Color);
		return Brush;
	};

	FButtonStyle Style;
	Style.SetNormal(Flat(CIColors::Button()));
	Style.SetHovered(Flat(CIColors::ButtonHover()));
	Style.SetPressed(Flat(CIColors::ButtonPressed()));
	Style.SetNormalPadding(FMargin(16.0f, 8.0f));
	Style.SetPressedPadding(FMargin(16.0f, 9.0f, 16.0f, 7.0f));

	UButton* Button = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass());
	Button->SetStyle(Style);
	Button->OnHovered.AddDynamic(this, &UCIWidgetBase::PlayHoverSound);

	UTextBlock* Text = MakeText(Label, FontSize, CIColors::Ice());
	Text->SetJustification(ETextJustify::Center);
	if (UButtonSlot* TextSlot = Cast<UButtonSlot>(Button->AddChild(Text)))
	{
		TextSlot->SetHorizontalAlignment(HAlign_Center);
		TextSlot->SetVerticalAlignment(VAlign_Center);
	}

	USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Box->SetWidthOverride(Width);
	Box->SetHeightOverride(FontSize * 2.2f);
	Box->AddChild(Button);

	OutButton = Button;
	return Box;
}

UCanvasPanelSlot* UCIWidgetBase::Place(UCanvasPanel* Root, UWidget* Widget, FVector2D Anchor, FVector2D Alignment, FVector2D Position)
{
	UCanvasPanelSlot* CanvasSlot = Root->AddChildToCanvas(Widget);
	CanvasSlot->SetAnchors(FAnchors(Anchor.X, Anchor.Y));
	CanvasSlot->SetAlignment(Alignment);
	CanvasSlot->SetPosition(Position);
	CanvasSlot->SetAutoSize(true);
	return CanvasSlot;
}

UCanvasPanelSlot* UCIWidgetBase::Fill(UCanvasPanel* Root, UWidget* Widget)
{
	UCanvasPanelSlot* CanvasSlot = Root->AddChildToCanvas(Widget);
	CanvasSlot->SetAnchors(FAnchors(0.0f, 0.0f, 1.0f, 1.0f));
	CanvasSlot->SetOffsets(FMargin(0.0f));
	return CanvasSlot;
}

void UCIWidgetBase::PlayHoverSound()
{
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_UI_Hover")));
}

void UCIWidgetBase::PlayClickSound()
{
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_UI_Click")));
}

void UCIWidgetBase::PlayBackSound()
{
	FCIAudio::Play2D(this, CIAssets::Sound(TEXT("S_UI_Back")));
}
