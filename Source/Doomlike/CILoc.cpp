#include "CILoc.h"
#include "CIGameSettings.h"
#include <stdarg.h>

namespace
{
	struct FLocRow { const TCHAR* Text[CILoc::NumLanguages]; };

	const FLocRow Rows[] = {
#include "CILocTable.inl"
	};

	const TMap<FString, int32>& Index()
	{
		static TMap<FString, int32> Map;
		if (Map.Num() == 0)
		{
			for (int32 i = 0; i < UE_ARRAY_COUNT(Rows); ++i)
			{
				Map.Add(Rows[i].Text[0], i);
			}
		}
		return Map;
	}
}

int32 CILoc::Language()
{
	const UCIGameSettings* Settings = UCIGameSettings::Get();
	return Settings ? FMath::Clamp(Settings->Language, 0, NumLanguages - 1) : 0;
}

FText CILoc::LanguageName(int32 InIndex)
{
	static const TCHAR* Names[] = { TEXT("T\u00DCRK\u00C7E"), TEXT("ENGLISH"), TEXT("ESPA\u00D1OL"), TEXT("DEUTSCH") };
	return FText::FromString(Names[FMath::Clamp(InIndex, 0, NumLanguages - 1)]);
}

FString CILoc::Tr(const FString& Source)
{
	const int32 Lang = Language();
	if (Lang == Turkish || Source.IsEmpty())
	{
		return Source;
	}
	if (const int32* Row = Index().Find(Source))
	{
		return Rows[*Row].Text[Lang];
	}
	return Source;
}

FText CILoc::T(const TCHAR* Source)
{
	return FText::FromString(Tr(Source));
}

FText CILoc::T(const FText& Source)
{
	return Language() == Turkish ? Source : FText::FromString(Tr(Source.ToString()));
}

FString CILoc::Printf(const TCHAR* Format, ...)
{
	const FString Template = Tr(Format);
	TCHAR Buffer[1024];
	const TCHAR* Fmt = *Template;
	va_list Args;
	va_start(Args, Format);
	const int32 Written = FCString::GetVarArgs(Buffer, UE_ARRAY_COUNT(Buffer), Fmt, Args);
	va_end(Args);
	if (Written < 0)
	{
		Buffer[UE_ARRAY_COUNT(Buffer) - 1] = 0;
	}
	return FString(Buffer);
}
