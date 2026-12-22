#include "UI/CICreditsWidget.h"
#include "CIAssets.h"
#include "CILoc.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/CanvasPanel.h"
#include "Components/CanvasPanelSlot.h"
#include "Components/Image.h"
#include "Components/TextBlock.h"
#include "Components/SizeBox.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"

void UCICreditsWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
}

void UCICreditsWidget::BuildWidget(UCanvasPanel* Root)
{
	UBorder* Dim = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Dim->SetBrushColor(FLinearColor(0.0f, 0.01f, 0.03f, 0.86f));
	Fill(Root, Dim);

	Roll = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Roll->SetVisibility(ESlateVisibility::HitTestInvisible);
	Place(Root, Roll, FVector2D(0.5f, 1.0f), FVector2D(0.5f, 0.0f), FVector2D::ZeroVector);
	auto Add = [this](UWidget* W, float Bottom)
	{
		if (UVerticalBoxSlot* S = W ? Roll->AddChildToVerticalBox(W) : nullptr)
		{
			S->SetHorizontalAlignment(HAlign_Center);
			S->SetPadding(FMargin(0.0f, 0.0f, 0.0f, Bottom));
		}
	};
	auto Role = [this, &Add](const TCHAR* What, const TCHAR* Who)
	{
		Add(MakeText(FText::FromString(What), 18, CIColors::Dim(), false), 4.0f);
		Add(MakeText(FText::FromString(Who), 28, CIColors::Ice()), 34.0f);
	};
	Add(MakeIcon(TEXT("T_Logo"), 3.0f), 60.0f);
	Role(TEXT("Oyun tasar\u0131m\u0131 ve y\u00F6netim"), TEXT("Eye Bridge Studios"));
	Role(TEXT("Programlama"), TEXT("Eye Bridge Studios"));
	Role(TEXT("Karakterler, silahlar ve d\u00FCnya"), TEXT("Eye Bridge Studios"));
	Role(TEXT("M\u00FCzik ve ses"), TEXT("Eye Bridge Studios"));
	Role(TEXT("Yap\u0131m deste\u011Fi"), TEXT("Claude  \u00B7  Anthropic"));
	Add(MakeDivider(420.0f), 34.0f);
	Role(TEXT("Oyun motoru"), TEXT("Unreal Engine 5"));
	Role(TEXT("Modelleme"), TEXT("Blender"));
	Add(MakeDivider(420.0f), 34.0f);
	UTextBlock* Legal = MakeText(FText::FromString(TEXT("Cold Inferno uses Unreal\u00AE Engine. Unreal\u00AE is a trademark or registered trademark of Epic Games, Inc. "
		"in the United States of America and elsewhere.\nUnreal\u00AE Engine, Copyright 1998 \u2013 2026, Epic Games, Inc. All rights reserved.")), 15, CIColors::Dim(), false);
	Legal->SetAutoWrapText(true);
	Legal->SetJustification(ETextJustify::Center);
	USizeBox* LegalSize = WidgetTree->ConstructWidget<USizeBox>(USizeBox::StaticClass());
	LegalSize->SetWidthOverride(900.0f);
	LegalSize->AddChild(Legal);
	Add(LegalSize, 80.0f);
	Add(MakeText(FText::FromString(TEXT("Oynad\u0131\u011F\u0131n i\u00E7in te\u015Fekk\u00FCrler.")), 30, CIColors::Gold()), 40.0f);
	Add(MakeText(FText::FromString(TEXT("\u00A9 2026 Eye Bridge Studios")), 18, CIColors::Ice(), false), 0.0f);

	Place(Root, MakeText(FText::FromString(TEXT("Kapatmak i\u00E7in bir tu\u015Fa bas")), 15, CIColors::Dim(), false),
		FVector2D(1.0f, 1.0f), FVector2D(1.0f, 1.0f), FVector2D(-28.0f, -20.0f));
}

void UCICreditsWidget::NativeTick(const FGeometry& MyGeometry, float InDeltaTime)
{
	Super::NativeTick(MyGeometry, InDeltaTime);
	Offset += InDeltaTime * 95.0f;
	if (!Roll)
	{
		return;
	}
	const float Travel = MyGeometry.GetLocalSize().Y + Roll->GetDesiredSize().Y;
	Roll->SetRenderTranslation(FVector2D(0.0f, -Offset - 60.0f));
	if (Travel > 100.0f && Offset > Travel + 40.0f)
	{
		Close();
	}
}

void UCICreditsWidget::Close()
{
	if (IsInViewport())
	{
		PlayBackSound();
		RemoveFromParent();
		OnClosed.ExecuteIfBound();
	}
}

FReply UCICreditsWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	Close();
	return FReply::Handled();
}

FReply UCICreditsWidget::NativeOnMouseButtonDown(const FGeometry& InGeometry, const FPointerEvent& InMouseEvent)
{
	Close();
	return FReply::Handled();
}
