#include "CILoading.h"
#include "CIAssets.h"
#include "CILoc.h"
#include "CIPlayerController.h"
#include "CIRun.h"
#include "Engine/Texture2D.h"
#include "Misc/App.h"
#include "Misc/CoreDelegates.h"
#include "Misc/PackageName.h"
#include "MoviePlayer.h"
#include "UObject/UObjectGlobals.h"
#include "Widgets/Images/SImage.h"
#include "Widgets/Images/SThrobber.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/Layout/SBox.h"
#include "Widgets/SOverlay.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"
#include "Styling/CoreStyle.h"

namespace
{
	FDelegateHandle GPreLoadHandle;
	FSlateBrush GLoadingLogo;

	const TCHAR* GLoadingTips[] = {
		TEXT("Durma. Ko\u015Fan oyuncu, ate\u015F toplar\u0131n\u0131n hepsinden h\u0131zl\u0131d\u0131r."),
		TEXT("Kafadan vuru\u015F iki kat hasar verir."),
		TEXT("Donmu\u015F bir d\u00FC\u015Fman daha \u00E7ok hasar al\u0131r ve par\u00E7alan\u0131r."),
		TEXT("Pas Rahibi yard\u0131mc\u0131 \u00E7a\u011F\u0131r\u0131r: \u00F6nce onu indir."),
		TEXT("Turuncu \u00E7ekirdekli kristaller hem seni hem onlar\u0131 patlat\u0131r."),
		TEXT("Arena temizlenince kontrol noktas\u0131 al\u0131n\u0131r."),
		TEXT("\u00C7atlak duvarlar patlamalarla k\u0131r\u0131l\u0131r."),
		TEXT("Kalkanl\u0131 bir boss mermiden korkmaz. Yeteneklerini sakla."),
		TEXT("G\u00F6lge yan\u0131nda belirir: s\u0131rt\u0131n\u0131 duvara ver."),
		TEXT("Ba\u015Far\u0131mlar can, z\u0131rh ve cephane kazand\u0131r\u0131r.") };

	void OnPreLoadMap(const FString& MapName)
	{
		if (IsRunningDedicatedServer() || IsRunningCommandlet() || GIsEditor || !IsMoviePlayerEnabled() || ACIPlayerController::IsDemoMode())
		{
			return;
		}
		const FString Level = FPackageName::GetShortName(MapName);
		FString Title;
		if (FCIRun::bEndless)
		{
			Title = CILoc::Tr(TEXT("SONSUZ ARENA"));
		}
		else if (!Level.Contains(TEXT("MainMenu")))
		{
			Title = CILoc::Tr(FCIRun::ChapterName(FCIRun::bShowcase ? 0 : FMath::Max(1, FCIRun::Stats.Chapter)));
		}
		const FString Tip = Title.IsEmpty() ? FString() : CILoc::Tr(GLoadingTips[FMath::RandRange(0, UE_ARRAY_COUNT(GLoadingTips) - 1)]);
		if (UTexture2D* Tex = CIAssets::Texture(TEXT("UI"), TEXT("T_Logo")))
		{
			Tex->AddToRoot();
			GLoadingLogo.SetResourceObject(Tex);
			GLoadingLogo.ImageSize = CIAssets::TexSize(Tex) * 2.0f;
			GLoadingLogo.DrawAs = ESlateBrushDrawType::Image;
		}
		FLoadingScreenAttributes Screen;
		Screen.bAutoCompleteWhenLoadingCompletes = true;
		Screen.bWaitForManualStop = false;
		Screen.MinimumLoadingScreenDisplayTime = Title.IsEmpty() ? 0.2f : 1.6f;
		Screen.WidgetLoadingScreen =
			SNew(SBorder)
			.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
			.BorderBackgroundColor(FLinearColor(0.002f, 0.006f, 0.014f, 1.0f))
			.Padding(0.0f)
			[
				SNew(SOverlay)
				+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Center)
				[
					SNew(SVerticalBox)
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.0f, 0.0f, 0.0f, 48.0f)
					[
						SNew(SImage).Image(&GLoadingLogo)
					]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.0f, 0.0f, 0.0f, 26.0f)
					[
						SNew(STextBlock).Text(FText::FromString(Title)).Font(CIAssets::Font(38, true)).ColorAndOpacity(FLinearColor(0.35f, 0.9f, 1.0f))
					]
					+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
					[
						SNew(STextBlock).Text(FText::FromString(Tip)).Font(CIAssets::Font(18, false)).ColorAndOpacity(FLinearColor(0.72f, 0.82f, 0.9f))
					]
				]
				+ SOverlay::Slot().HAlign(HAlign_Center).VAlign(VAlign_Bottom).Padding(0.0f, 0.0f, 0.0f, 70.0f)
				[
					SNew(SThrobber).NumPieces(5)
				]
			];
		GetMoviePlayer()->SetupLoadingScreen(Screen);
	}
}

void CILoading::Register()
{
	GPreLoadHandle = FCoreUObjectDelegates::PreLoadMap.AddStatic(&OnPreLoadMap);
}

void CILoading::Unregister()
{
	FCoreUObjectDelegates::PreLoadMap.Remove(GPreLoadHandle);
}
