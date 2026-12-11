#include "UI/CIPauseMenuWidget.h"
#include "CIPlayerController.h"
#include "UI/CISettingsWidget.h"
#include "Blueprint/WidgetTree.h"
#include "Components/Border.h"
#include "Components/Button.h"
#include "Components/CanvasPanel.h"
#include "Components/SizeBox.h"
#include "Components/TextBlock.h"
#include "Components/VerticalBox.h"
#include "Components/VerticalBoxSlot.h"

void UCIPauseMenuWidget::NativeOnInitialized()
{
	Super::NativeOnInitialized();
	SetIsFocusable(true);
}

void UCIPauseMenuWidget::BuildWidget(UCanvasPanel* Root)
{
	UBorder* Dim = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Dim->SetBrushColor(FLinearColor(0.0f, 0.02f, 0.05f, 0.65f));
	Fill(Root, Dim);

	Panel = WidgetTree->ConstructWidget<UBorder>(UBorder::StaticClass());
	Panel->SetBrush(CIBrush::Box(TEXT("Frame"), 8.0f, CIColors::Panel()));
	Panel->SetPadding(FMargin(48.0f, 32.0f));
	Place(Root, Panel, FVector2D(0.5f, 0.5f), FVector2D(0.5f, 0.5f), FVector2D::ZeroVector);

	UVerticalBox* Box = WidgetTree->ConstructWidget<UVerticalBox>(UVerticalBox::StaticClass());
	Panel->SetContent(Box);

	auto AddCentered = [Box](UWidget* Widget, float Bottom)
	{
		if (UVerticalBoxSlot* BoxSlot = Box->AddChildToVerticalBox(Widget))
		{
			BoxSlot->SetHorizontalAlignment(HAlign_Center);
			BoxSlot->SetPadding(FMargin(0.0f, 0.0f, 0.0f, Bottom));
		}
	};

	AddCentered(MakeText(FText::FromString(TEXT("DURAKLATILDI")), 44, CIColors::Cyan()), 26.0f);

	UButton* Resume = nullptr;
	UButton* SettingsButton = nullptr;
	UButton* MainMenu = nullptr;
	UButton* Quit = nullptr;
	AddCentered(MakeButton(FText::FromString(TEXT("DEVAM ET")), Resume), 12.0f);
	AddCentered(MakeButton(FText::FromString(TEXT("AYARLAR")), SettingsButton), 12.0f);
	AddCentered(MakeButton(FText::FromString(TEXT("ANA MEN\u00DC")), MainMenu), 12.0f);
	AddCentered(MakeButton(FText::FromString(TEXT("MASA\u00DCST\u00DCNE \u00C7IK")), Quit), 0.0f);

	Resume->OnClicked.AddDynamic(this, &UCIPauseMenuWidget::OnResumeClicked);
	SettingsButton->OnClicked.AddDynamic(this, &UCIPauseMenuWidget::OnSettingsClicked);
	MainMenu->OnClicked.AddDynamic(this, &UCIPauseMenuWidget::OnMainMenuClicked);
	Quit->OnClicked.AddDynamic(this, &UCIPauseMenuWidget::OnQuitClicked);
}

void UCIPauseMenuWidget::OnResumeClicked()
{
	PlayClickSound();
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetOwningPlayer()))
	{
		PC->ResumeGame();
	}
}

void UCIPauseMenuWidget::OnSettingsClicked()
{
	PlayClickSound();
	if (!Settings)
	{
		Settings = CreateWidget<UCISettingsWidget>(GetOwningPlayer(), UCISettingsWidget::StaticClass());
		if (!Settings)
		{
			return;
		}
		Settings->OnClosed.BindUObject(this, &UCIPauseMenuWidget::OnSettingsClosed);
	}
	Panel->SetVisibility(ESlateVisibility::Collapsed);
	Settings->AddToViewport(60);
	Settings->SetKeyboardFocus();
}

void UCIPauseMenuWidget::OnSettingsClosed()
{
	if (Panel)
	{
		Panel->SetVisibility(ESlateVisibility::Visible);
	}
	SetKeyboardFocus();
}

void UCIPauseMenuWidget::CloseSettings()
{
	if (Settings && Settings->IsInViewport())
	{
		Settings->RemoveFromParent();
	}
	if (Panel)
	{
		Panel->SetVisibility(ESlateVisibility::Visible);
	}
}

void UCIPauseMenuWidget::OnMainMenuClicked()
{
	PlayClickSound();
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetOwningPlayer()))
	{
		PC->GoToMainMenu();
	}
}

void UCIPauseMenuWidget::OnQuitClicked()
{
	if (ACIPlayerController* PC = Cast<ACIPlayerController>(GetOwningPlayer()))
	{
		PC->QuitToDesktop();
	}
}

FReply UCIPauseMenuWidget::NativeOnKeyDown(const FGeometry& InGeometry, const FKeyEvent& InKeyEvent)
{
	if (InKeyEvent.GetKey() == EKeys::Escape || InKeyEvent.GetKey() == EKeys::P)
	{
		OnResumeClicked();
		return FReply::Handled();
	}
	return Super::NativeOnKeyDown(InGeometry, InKeyEvent);
}
