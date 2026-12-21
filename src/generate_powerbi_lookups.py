import pycountry
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

country_list = []

for country in pycountry.countries:
	# print(country.alpha_2, country.name)
	country_dict = {}
	country_dict["country_code"] = country.alpha_2
	country_dict["country_name"] = country.name
	country_list.append(country_dict)

# print(country_list[:5])

country_list.extend(
	[
		{"country_code": "AN", "country_name": "Netherlands Antilles"},
		{"country_code": "CS", "country_name": "Serbia and Montenegro"},
		{"country_code": "SU", "country_name": "Soviet Union"},
		{"country_code": "XC", "country_name": "Czechoslovakia"},
		{"country_code": "XG", "country_name": "East Germany"},
		{"country_code": "XK", "country_name": "Kosovo"},
		{"country_code": "YU", "country_name": "Yugoslavia"},
		{"country_code": "XI", "country_name": "Northern Ireland (inferred)"},
		{"country_code": "UR", "country_name": "Unknown (UR)"},
	]
)

country_df = pd.DataFrame(country_list)

print(country_df.head())
print(country_df.shape)
print(country_df["country_code"].duplicated().sum())
print(country_df.isna().sum())

country_df.to_csv(
	PROCESSED_DIR / "country_lookup.csv", index=False, encoding="utf-8-sig"
)

language_list = []
for language in pycountry.languages:
	if hasattr(language, "alpha_2"):
		# print(language.alpha_2, language.name)
		language_dict = {}
		language_dict["language_code"] = language.alpha_2
		language_dict["language_name"] = language.name

		language_list.append(language_dict)


language_list.extend(
	[
		{"language_code": "cn", "language_name": "Cantonese"},
		{"language_code": "xx", "language_name": "No Language"},
	]
)

language_df = pd.DataFrame(language_list)

print(language_df.head())
print(language_df.shape)
print(language_df["language_code"].duplicated().sum())
print(language_df.isna().sum())

language_df.to_csv(
	PROCESSED_DIR / "language_lookup.csv", index=False, encoding="utf-8-sig"
)
