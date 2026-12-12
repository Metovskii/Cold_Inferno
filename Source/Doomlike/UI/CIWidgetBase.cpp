#include "UI/CIWidgetBase.h"
#include "CILoc.h"
#include "CIAssets.h"
#include "CIGameSettings.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Button.h"
#include "Components/ButtonSlot.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/ScaleBox.h"
#include "Components/Border.h"
#include "Components/Image.h"
#include "Components/Overlay.h"
#include "Components/OverlaySlot.h"
#include "Engine/Texture2D.h"
#include "Styling/CoreStyle.h"
#include "Styling/SlateTypes.h"

FSlateBrush CIBrush::Box(const TCHAR* Name, float MarginPixels, const FLinearColor& Fallback, float Scale, float MarginYPixels)
{
	FSlateBrush Brush;
	Brush.DrawAs = ESlateBrushDrawType::Box;
	UTexture2D* Tex = CIAssets::Texture(TEXT("UI"), FString(TEXT("T_UI_")) + Name);
	if (!Tex)
	{
		Brush.TintColor = FSlateColor(Fallback);
		return Brush;
	}
	const FVector2D Size = CIAssets::TexSize(Tex);
	Brush.SetResourceObject(Tex);
	Brush.ImageSize = Size * Scale;
	Brush.Margin = FMargin(MarginPixels / Size.X, (MarginYPixels >= 0.0f ? MarginYPixels : MarginPixels) / Size.Y);
	Brush.TintColor = FSlateColor(FLinearColor::White);
	return Brush;
}

FSlateBrush CIBrush::Image(UTexture2D* Texture, float Scale)
{
	FSlateBrush Brush;
	Brush.DrawAs = ESlateBrushDrawType::Image;
	if (Texture)
	{
		Brush.SetResourceObject(Texture);
		Brush.ImageSize = CIAssets::TexSize(Texture) * Scale;
	}
	return Brush;
}

UTextBlock* UCIWidgetBase::ButtonText(UButton* Button)
{
	UWidget* Child = Button ? Button->GetChildAt(0) : nullptr;
	if (UScaleBox* Fit = Cast<UScaleBox>(Child))
	{
		Child = Fit->GetChildAt(0);
	}
	return Cast<UTextBlock>(Child);
}

UBorder* UCIWidgetBase::MakeFrame(bool bGold, FMargin InPadding)
{
	UBorder* Frame = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Frame->SetBrush(CIBrush::Box(bGold ? TEXT("FrameGold") : TEXT("Frame"), 8.0f, CIColors::Panel()));
	Frame->SetPadding(InPadding);
	return Frame;
}

UWidget* UCIWidgetBase::MakeBanner(const FText& Text, int32 Size, bool bGold)
{
	UBorder* Ribbon = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Ribbon->SetBrush(CIBrush::Box(bGold ? TEXT("BannerGold") : TEXT("Banner"), 12.0f, FLinearColor(0.02f, 0.2f, 0.3f, 0.9f), 3.0f, 6.0f));
	Ribbon->SetPadding(FMargin(Size * 2.0f, Size * 0.25f, Size * 2.0f, Size * 0.35f));
	Ribbon->SetHorizontalAlignment(HAlign_Center);
	Ribbon->SetVerticalAlignment(VAlign_Center);
	UTextBlock* Label = MakeText(Text, Size, bGold ? CIColors::Gold() : CIColors::Ice());
	Label->SetJustification(ETextJustify::Center);
	Ribbon->SetContent(Label);
	return Ribbon;
}

UWidget* UCIWidgetBase::MakeDivider(float Width)
{
	UBorder* Line = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Line->SetBrush(CIBrush::Box(TEXT("Divider"), 12.0f, FLinearColor(0.2f, 0.5f, 0.6f, 0.6f), 3.0f, 0.0f));
	Line->SetPadding(FMargin(0.0f));
	USizeBox* Box = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	Box->SetWidthOverride(Width);
	Box->SetHeightOverride(18.0f);
	Box->AddChild(Line);
	return Box;
}

UImage* UCIWidgetBase::MakeIcon(const TCHAR* Name, float Scale, const FLinearColor& Tint)
{
	UTexture2D* Tex = CIAssets::Texture(TEXT("UI"), Name);
	if (!Tex)
	{
		return nullptr;
	}
	UImage* Icon = WidgetTree->ConstructWidget<UImage>(UImage::StaticClass());
	Icon->SetBrush(CIBrush::Image(Tex, Scale));
	Icon->SetColorAndOpacity(Tint);
	return Icon;
}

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
	Block->SetText(CILoc::T(Text));
	Block->SetFont(CIAssets::Font(Size, bBold));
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
	if (CIAssets::Texture(TEXT("UI"), TEXT("T_UI_Btn")))
	{
		Style.SetNormal(CIBrush::Box(TEXT("Btn"), 5.0f, CIColors::Button()));
		Style.SetHovered(CIBrush::Box(TEXT("BtnHover"), 5.0f, CIColors::ButtonHover()));
		Style.SetPressed(CIBrush::Box(TEXT("BtnPress"), 5.0f, CIColors::ButtonPressed()));
		Style.SetDisabled(CIBrush::Box(TEXT("BtnOff"), 5.0f, CIColors::Button()));
	}
	else
	{
		Style.SetNormal(Flat(CIColors::Button()));
		Style.SetHovered(Flat(CIColors::ButtonHover()));
		Style.SetPressed(Flat(CIColors::ButtonPressed()));
	}
	Style.SetNormalPadding(FMargin(16.0f, 8.0f));
	Style.SetPressedPadding(FMargin(16.0f, 9.0f, 16.0f, 7.0f));

	UButton* Button = WidgetTree->ConstructWidget<UButton>(UButton::StaticClass());
	Button->SetStyle(Style);
	Button->OnHovered.AddDynamic(this, &UCIWidgetBase::PlayHoverSound);

	UTextBlock* Text = MakeText(Label, FontSize, CIColors::Ice());
	Text->SetJustification(ETextJustify::Center);
	// The label shrinks to fit the button (long translations never spill out of the box).
	UScaleBox* Fit = WidgetTree->ConstructWidget<UScaleBox>(UScaleBox::StaticClass());
	Fit->SetStretch(EStretch::ScaleToFit);
	Fit->SetStretchDirection(EStretchDirection::DownOnly);
	Fit->AddChild(Text);
	if (UButtonSlot* TextSlot = Cast<UButtonSlot>(Button->AddChild(Fit)))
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
