from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Literal

from app.models.education import ContentStatus, ContentTrack
from app.schemas.geography import SupportedLocale

MEDICAL_DISCLAIMERS: dict[SupportedLocale, str] = {
    "en": (
        "General health education only — NOT a medical diagnosis tool. "
        "Always consult a doctor promptly if you or a family member has fever. "
        "For warning signs, go to hospital immediately or call 1990 Suwa Seriya."
    ),
    "si": (
        "මෙය සාමාන්‍ය සෞඛ්‍ය දැනුවත් කිරීමක් පමණි — රෝග විනිශ්චය මෙවලමක් නොවේ. "
        "උණ ඇත්නම් වහාම වෛද්‍යවරයෙකු හමුවන්න. අනතුරුදායක ලක්ෂණ ඇත්නම් "
        "වහාම රෝහලට යන්න හෝ 1990 සුව සැරිය අමතන්න."
    ),
    "ta": (
        "இது பொதுவான சுகாதாரக் கல்வி மட்டுமே — மருத்துவ நோயறிதல் கருவி அல்ல. "
        "காய்ச்சல் இருந்தால் உடனடியாக மருத்துவரை அணுகவும். அபாய அறிகுறிகள் இருந்தால் "
        "உடனடியாக வைத்தியசாலைக்குச் செல்லவும் அல்லது 1990 சுவ செரியாவை அழைக்கவும்."
    ),
}


@dataclass(slots=True)
class LocalizedLessonText:
    title: str
    summary: str
    points: list[str]


@dataclass(slots=True)
class ContentRecord:
    slug: str
    track: ContentTrack
    order_index: int
    version: int
    status: ContentStatus
    clinical_reviewer_name: str | None
    clinical_reviewer_org: str | None
    approved_on: datetime | None
    next_review_due: datetime | None
    translations: dict[SupportedLocale, LocalizedLessonText] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class SpeciesSeed:
    species: str
    is_dengue_vector: bool
    role: dict[SupportedLocale, str]
    recognise: dict[SupportedLocale, str]


@dataclass(frozen=True, slots=True)
class MythFactSeed:
    id: str
    verdict: Literal["myth", "fact"]
    statement: dict[SupportedLocale, str]
    explanation: dict[SupportedLocale, str]


@dataclass(frozen=True, slots=True)
class FixCardSeed:
    fix_key: str
    category: dict[SupportedLocale, str]
    examples: dict[SupportedLocale, str]
    action_fix: dict[SupportedLocale, str]


@dataclass(frozen=True, slots=True)
class QuizQuestionSeed:
    question_id: str
    correct_index: int
    prompt: dict[SupportedLocale, str]
    options: dict[SupportedLocale, list[str]]
    explanation: dict[SupportedLocale, str]


@dataclass(frozen=True, slots=True)
class QuizSeed:
    quiz_id: str
    track: ContentTrack
    title: dict[SupportedLocale, str]
    questions: tuple[QuizQuestionSeed, ...]


def build_seed_content_items() -> list[ContentRecord]:
    approved_date = datetime(2026, 8, 1, 0, 0, tzinfo=UTC)
    next_due = approved_date + timedelta(days=365)
    reviewer = "Dr. Clinical Review Panel (Pending NDCU Sign-off)"
    org = "National Dengue Control Unit / Ministry of Health Alignment"

    return [
        # --- Track A: Mosquitoes, Spread & Prevention ---
        ContentRecord(
            slug="how-dengue-spreads",
            track=ContentTrack.MOSQUITO_PREVENTION,
            order_index=1,
            version=1,
            status=ContentStatus.PUBLISHED,
            clinical_reviewer_name=reviewer,
            clinical_reviewer_org=org,
            approved_on=approved_date,
            next_review_due=next_due,
            translations={
                "en": LocalizedLessonText(
                    title="How Dengue Spreads",
                    summary="Daytime-biting female Aedes mosquitoes transmit dengue — never directly person-to-person.",
                    points=[
                        "Dengue passes from an infected person to a female Aedes mosquito when she bites; 8–12 days later she can infect others for life.",
                        "Only female mosquitoes bite. Aedes bites mainly in daylight, peaking in early morning and late afternoon, and indoors.",
                        "Dengue does not spread directly from person to person through touch or coughing (rare vertical or blood transmission only).",
                    ],
                ),
                "si": LocalizedLessonText(
                    title="ඩෙංගු පැතිරෙන ආකාරය",
                    summary="දිවා කාලයේ දෂ්ට කරන ගැහැණු ඊඩිස් මදුරුවන් ඩෙංගු වෛරසය පතුරුවයි.",
                    points=[
                        "ආසාදිත පුද්ගලයෙකුට දෂ්ට කළ ගැහැණු ඊඩිස් මදුරුවෙකුට දින 8–12 කට පසු ජීවිත කාලය පුරාම රෝගය පැතිරවිය හැකිය.",
                        "දෂ්ට කරන්නේ ගැහැණු මදුරුවා පමණි. උදෑසන සහ සවස් කාලයේ දිවා ආලෝකයේ මෙන්ම නිවස තුළද දෂ්ට කරයි.",
                        "ඩෙංගු ස්පර්ශයෙන් හෝ කැස්සෙන් පුද්ගලයෙකුගෙන් පුද්ගලයෙකුට සෘජුව බෝ නොවේ.",
                    ],
                ),
                "ta": LocalizedLessonText(
                    title="டெங்கு எவ்வாறு பரவுகிறது",
                    summary="பகலில் கடிக்கும் பெண் ஏடிஸ் நுளம்புகள் டெங்கு வைரஸைப் பரப்புகின்றன.",
                    points=[
                        "பாதிக்கப்பட்ட நபரைக் கடித்த பெண் ஏடிஸ் நுளம்பு 8–12 நாட்களுக்குப் பிறகு வாழ்நாள் முழுவதும் மற்றவர்களுக்குப் பரப்பும்.",
                        "பெண் நுளம்பு மட்டுமே கடிக்கும். அதிகாலை மற்றும் மாலை வேளைகளில் பகலிலும் வீட்டிற்குள்ளும் கடிக்கும்.",
                        "தொடுதல் அல்லது இருமல் மூலம் மனிதரிடமிருந்து மனிதருக்கு நேரடியாக டெங்கு பரவாது.",
                    ],
                ),
            },
        ),
        ContentRecord(
            slug="mosquito-life-cycle",
            track=ContentTrack.MOSQUITO_PREVENTION,
            order_index=2,
            version=1,
            status=ContentStatus.PUBLISHED,
            clinical_reviewer_name=reviewer,
            clinical_reviewer_org=org,
            approved_on=approved_date,
            next_review_due=next_due,
            translations={
                "en": LocalizedLessonText(
                    title="Mosquito Life Cycle (7 to 10 Days)",
                    summary="Eggs glued above the waterline survive dry for months and hatch with the next rain.",
                    points=[
                        "Egg: Glued just above the waterline on inner container walls; survives dry for months until water rises again.",
                        "Larva (wriggler): Feeds in stagnant water for 5–7 days.",
                        "Pupa (tumbler): Non-feeding resting stage lasting about 2 days.",
                        "Adult: Emerges in 7–10 days in warm Sri Lankan weather — weekly clean-ups break the cycle before adults fly.",
                    ],
                ),
                "si": LocalizedLessonText(
                    title="මදුරු ජීවන චක්‍රය (දින 7 සිට 10 දක්වා)",
                    summary="ජල මට්ටමට ඉහළින් ඇලවූ බිත්තර මාස ගණනක් වියළිව පවතින අතර වැස්ස සමඟ පුපුරයි.",
                    points=[
                        "බිත්තර: භාජනවල ඇතුළු බිත්තිවල ජල මට්ටමට ඉහළින් අලවයි; මාස ගණනක් වියළිව ජීවත් වේ.",
                        "කීටයා: දින 5–7 ක් ජලයේ ආහාර ගනිමින් වැඩෙයි.",
                        "පිලවා: ආහාර නොගන්නා අවධිය, දින 2 ක් පමණ පවතී.",
                        "වැඩිහිටි මදුරුවා: උණුසුම් කාලගුණයේදී දින 7–10 කින් සම්පූර්ණ වන නිසා සතිපතා පිරිසිදු කිරීම අත්‍යවශ්‍ය වේ.",
                    ],
                ),
                "ta": LocalizedLessonText(
                    title="நுளம்பு வாழ்க்கைச் சுழற்சி (7 முதல் 10 நாட்கள்)",
                    summary="நீர்மட்டத்திற்கு மேலே ஒட்டப்பட்ட முட்டைகள் பல மாதங்கள் உலர்ந்த நிலையில் உயிர்வாழும்.",
                    points=[
                        "முட்டை: பாத்திரத்தின் உள்பக்கச் சுவரில் நீர்மட்டத்திற்கு சற்று மேலே ஒட்டப்படும்; பல மாதங்கள் உலர்ந்து உயிர்வாழும்.",
                        "குடம்பி (லார்வா): தேங்கிய நீரில் 5–7 நாட்கள் உணவருந்தி வளரும்.",
                        "கூட்டுப்புழு: உணவருந்தாத நிலை, சுமார் 2 நாட்கள் நீடிக்கும்.",
                        "முதிர் நுளம்பு: வெப்பமான காலநிலையில் 7–10 நாட்களில் உருவாகும் — வாராந்திர சுத்தப்படுத்தல் சுழற்சியை முறிக்கும்.",
                    ],
                ),
            },
        ),
        ContentRecord(
            slug="sri-lanka-breeding-sites",
            track=ContentTrack.MOSQUITO_PREVENTION,
            order_index=3,
            version=1,
            status=ContentStatus.PUBLISHED,
            clinical_reviewer_name=reviewer,
            clinical_reviewer_org=org,
            approved_on=approved_date,
            next_review_due=next_due,
            translations={
                "en": LocalizedLessonText(
                    title="Where Sri Lankans Find Breeding Sites",
                    summary="Hidden clean-water pockets around homes, schools, temples, and construction sites.",
                    points=[
                        "Home: Flower vases, plant saucers, fridge-back trays, tile roof gutters, king coconut shells, clay pots, tyres, unused toilets.",
                        "Public & Workplaces: Schools, temple flower offerings, bus stands, construction sumps, plantation line rooms, vacant plots.",
                        "Weekly 10-minute routine: Empty, scrub inner walls, dry and invert buckets, cover tanks tightly, and clear roof gutters.",
                        "Legal duty: PHIs enforce premises compliance under the Quarantine and Prevention of Diseases Ordinance.",
                    ],
                ),
                "si": LocalizedLessonText(
                    title="ශ්‍රී ලංකාවේ බහුලව හමුවන මදුරු බෝවන ස්ථාන",
                    summary="නිවාස, පාසල්, පන්සල්, කර්මාන්තශාලා සහ ඉදිකිරීම් ස්ථානවල පිරිසිදු ජලය රැඳෙන තැන්.",
                    points=[
                        "නිවසේදී: මල් බඳුන්, පෝච්චි තැටි, ශීතකරණ තැටි, උළු වහල පීලි, තැඹිලි කෝම්බ, මැටි බඳුන්, ටයර් සහ භාවිත නොකරන වැසිකිළි.",
                        "පොදු ස්ථාන: පාසල්, විහාරස්ථාන මල් බඳුන්, බස් නැවතුම්පොළ, ඉදිකිරීම් වළවල්, වතු ලයින් කාමර සහ පාළු ඉඩම්.",
                        "සතිපතා මිනිත්තු 10 පුරුද්ද: ජලය ඉවත් කර බිත්ති අතුල්ලා සෝදන්න, බාල්දි උඩු යටිකුරු කරන්න, වහල පීලි සුද්ද කරන්න.",
                        "නීතිමය වගකීම: මදුරු බෝවන ස්ථාන පවත්වාගෙන යෑමට එරෙහිව PHI නිලධාරීන් නීතිමය පියවර ගනී.",
                    ],
                ),
                "ta": LocalizedLessonText(
                    title="இலங்கையில் நுளம்பு பெருகும் பொதுவான இடங்கள்",
                    summary="வீடுகள், பாடசாலைகள், கோவில்கள், தோட்ட லயன் அறைகள் மற்றும் கட்டுமான தளங்கள்.",
                    points=[
                        "வீட்டில்: பூச்சாடிகள், பூச்சட்டி தட்டுகள், குளிர்சாதனப் பெட்டி தட்டுகள், ஓட்டுக் கூரை வடிகால், இளநீர் சிரட்டை, மட்பாண்டம், டயர்கள்.",
                        "பொது இடங்கள்: பாடசாலைகள், கோவில் மலர் பாத்திரங்கள், பேருந்து நிலையம், கட்டுமானத் தொட்டிகள், தோட்ட லயன் அறைகள்.",
                        "வாராந்திர 10 நிமிட வழக்கம்: நீரை அகற்றி உள்பக்கச் சுவர்களைத் தேய்த்துக் கழுவவும், வாளிகளை கவிழ்த்து வைக்கவும்.",
                        "சட்டக் கடமை: நுளம்பு பெருகும் இடங்களை வைத்திருப்போருக்கு எதிராக PHI சட்ட நடவடிக்கை எடுப்பார்.",
                    ],
                ),
            },
        ),
        # --- Track B: Dengue Illness, Stages & What To Do ---
        ContentRecord(
            slug="dengue-illness-stages",
            track=ContentTrack.DENGUE_ILLNESS,
            order_index=1,
            version=1,
            status=ContentStatus.PUBLISHED,
            clinical_reviewer_name=reviewer,
            clinical_reviewer_org=org,
            approved_on=approved_date,
            next_review_due=next_due,
            translations={
                "en": LocalizedLessonText(
                    title="Stages of Dengue Illness (Febrile, Critical, Recovery)",
                    summary="The Critical Phase starts around Days 3–7 JUST AS FEVER FALLS — never relax when temperature drops.",
                    points=[
                        "Febrile Phase (Days 1–4): Sudden high fever, headache, pain behind eyes, body/joint pain, nausea. See a doctor early; use PARACETAMOL ONLY — strictly avoid aspirin, ibuprofen, diclofenac, steroids, and antibiotics.",
                        "Critical Phase (Days 3–7, as fever falls): Plasma leakage may start and platelets drop. Requires daily medical review and blood counts (FBC) as advised; go to hospital immediately if any warning sign appears.",
                        "Recovery Phase (Day 7+): Fluid returns to blood vessels; appetite and energy return. Continue rest and follow-up visits.",
                    ],
                ),
                "si": LocalizedLessonText(
                    title="ඩෙංගු රෝගයේ අවධි තුන (උණ, අවදානම්, සුවවීමේ අවධිය)",
                    summary="උණ බසින දින 3–7 අතර අවදානම් අවධිය ආරම්භ වේ — උණ අඩුවූ පමණින් සැලකිල්ල අඩු නොකරන්න.",
                    points=[
                        "උණ අවධිය (දින 1–4): තද උණ, හිසරදය, ඇස් පිටුපස වේදනාව, ඇඟපත වේදනාව. වහාම වෛද්‍යවරයෙකු හමුවන්න; උණට පැරසිටමෝල් පමණක් ගන්න — ඇස්පිරින්, අයිබියුප්‍රොෆෙන්, ඩයික්ලොෆෙනැක්, ස්ටෙරොයිඩ් සහ ප්‍රතිජීවක සම්පූර්ණයෙන් වළකින්න.",
                        "අවදානම් අවධිය (දින 3–7, උණ බසින විට): රුධිර ප්ලාස්මා කාන්දු වීම සහ පට්ටිකා අඩුවීම සිදුවිය හැක. දෛනික වෛද්‍ය පරීක්ෂාව සහ FBC පරීක්ෂණ අවශ්‍යයි.",
                        "සුවවීමේ අවධිය (දින 7 න් පසු): රුධිර නාල වෙත දියර නැවත පැමිණේ; විවේකය සහ වෛද්‍ය පසු විපරම් දිගටම කරන්න.",
                    ],
                ),
                "ta": LocalizedLessonText(
                    title="டெங்கு நோயின் மூன்று நிலைகள் (காய்ச்சல், ஆபத்தான, மீட்சி நிலை)",
                    summary="காய்ச்சல் குறையும் 3–7 ஆம் நாட்களில் ஆபத்தான நிலை தொடங்கும் — காய்ச்சல் தணிந்ததும் அலட்சியமாக இருக்காதீர்கள்.",
                    points=[
                        "காய்ச்சல் நிலை (நாள் 1–4): திடீர் கடும் காய்ச்சல், தலைவலி, கண்களுக்குப் பின்னால் வலி, மூட்டு வலி. காய்ச்சலுக்கு பாராசிட்டமோல் மட்டுமே பயன்படுத்தவும் — ஆஸ்பிரின், ஐபுப்ரோஃபன், டைக்ளோஃபெனாக், ஸ்டீராய்டுகள் மற்றும் ஆன்டிபயாடிக் மருந்துகளைத் தவிர்க்கவும்.",
                        "ஆபத்தான நிலை (நாள் 3–7, காய்ச்சல் குறையும் போது): பிளாஸ்மா கசிவு மற்றும் பிளேட்லெட்டுகள் குறையலாம். தினசரி மருத்துவப் பரிசோதனை மற்றும் இரத்தப் பரிசோதனை (FBC) அவசியம்.",
                        "மீட்சி நிலை (நாள் 7+): திரவம் இரத்த நாளங்களுக்குத் திரும்பும்; ஓய்வு மற்றும் தொடர் மருத்துவப் பரிசோதனைகளைத் தொடரவும்.",
                    ],
                ),
            },
        ),
        ContentRecord(
            slug="dengue-warning-signs",
            track=ContentTrack.DENGUE_ILLNESS,
            order_index=2,
            version=1,
            status=ContentStatus.PUBLISHED,
            clinical_reviewer_name=reviewer,
            clinical_reviewer_org=org,
            approved_on=approved_date,
            next_review_due=next_due,
            translations={
                "en": LocalizedLessonText(
                    title="Red-Flag Warning Signs — Go to Hospital Immediately",
                    summary="If any single warning sign below appears, seek emergency hospital care or call 1990 Suwa Seriya.",
                    points=[
                        "Severe abdominal pain or persistent vomiting.",
                        "Bleeding from gums, nose, vomit, or stool (including black/tarry stools).",
                        "Cold, clammy skin; restlessness, drowsiness, dizziness, or confusion.",
                        "Very little or no urine for 6 hours or more.",
                        "Difficulty breathing, or fever settling while the patient looks worse.",
                    ],
                ),
                "si": LocalizedLessonText(
                    title="අනතුරුදායක ලක්ෂණ — වහාම රෝහලට යන්න (1990)",
                    summary="පහත ඕනෑම එක් ලක්ෂණයක් හෝ ඇත්නම් වහාම හදිසි රෝහල් ප්‍රතිකාර ලබාගන්න.",
                    points=[
                        "තද බඩේ කැක්කුම හෝ නොනවත්වා වමනය යෑම.",
                        "විදුරුමස්, නාසය, වමනය හෝ මළපහ සමඟ ලේ යෑම (කළු පැහැති මළපහ).",
                        "සම සීතල වී දහඩිය දැමීම; නොසන්සුන් බව, නිදිමත හෝ සිහිමඳ ගතිය.",
                        "පැය 6 ක් හෝ ඊට වැඩි කාලයක් මුත්‍රා පිට නොවීම හෝ ඉතා අඩු වීම.",
                        "හුස්ම ගැනීමේ අපහසුව හෝ උණ අඩු වෙද්දී රෝගියා වඩාත් අසාධ්‍ය ලෙස පෙනීම.",
                    ],
                ),
                "ta": LocalizedLessonText(
                    title="அபாய அறிகுறிகள் — உடனடியாக வைத்தியசாலைக்குச் செல்லவும் (1990)",
                    summary="கீழே உள்ள எந்த ஒரு அறிகுறி தோன்றினாலும் உடனடியாக அவசர மருத்துவ உதவி நாடவும்.",
                    points=[
                        "கடுமையான வயிற்று வலி அல்லது தொடர்ச்சியான வாந்தி.",
                        "ஈறு, மூக்கு, வாந்தி அல்லது மலத்தில் இரத்தப்போக்கு (கருப்பு நிற மலம்).",
                        "குளிர்ந்த ஈரமான சருமம்; அமைதியின்மை, தூக்கக் கலக்கம் அல்லது மயக்கம்.",
                        "6 மணி நேரத்திற்கும் மேலாக மிகக் குறைவான அல்லது சிறுநீர் வெளியேறாமை.",
                        "மூச்சுத் திணறல் அல்லது காய்ச்சல் தணிந்தும் நோயாளி மேலும் சோர்வடைதல்.",
                    ],
                ),
            },
        ),
        ContentRecord(
            slug="high-risk-and-home-care",
            track=ContentTrack.DENGUE_ILLNESS,
            order_index=3,
            version=1,
            status=ContentStatus.PUBLISHED,
            clinical_reviewer_name=reviewer,
            clinical_reviewer_org=org,
            approved_on=approved_date,
            next_review_due=next_due,
            translations={
                "en": LocalizedLessonText(
                    title="Higher-Risk Groups & Safe Home Care",
                    summary="Early medical supervision for vulnerable patients plus safe hydration and mosquito-net protection.",
                    points=[
                        "Higher-risk groups: Infants and young children, pregnant women, older adults, people with diabetes/heart/kidney/chronic disease, and anyone with a prior dengue infection.",
                        "Hydration: Oral fluids (ORS, king coconut water, rice kanji, soups) in small frequent sips — no unproven herbal or injectable remedies without doctor's advice.",
                        "Protect others: Keep the fever patient resting under a mosquito net during daytime so Aedes mosquitoes cannot bite and spread dengue to family or neighbours.",
                        "Notify your PHI if a neighbour is also ill, and inform your school or workplace so premises can be checked.",
                    ],
                ),
                "si": LocalizedLessonText(
                    title="වැඩි අවදානම් කණ්ඩායම් සහ ආරක්ෂිත නිවසේ සත්කාර",
                    summary="අවදානම් පුද්ගලයන් සඳහා කඩිනම් වෛද්‍ය අධීක්ෂණය, දියර ලබාදීම සහ මදුරු දැලක් භාවිතය.",
                    points=[
                        "වැඩි අවදානම් කණ්ඩායම්: කුඩා දරුවන්, ගැබිනි මව්වරුන්, වැඩිහිටියන්, දියවැඩියාව/හෘද/වකුගඩු රෝගීන් සහ පෙර ඩෙංගු වැළඳුණු අය.",
                        "දියර ලබාදීම: ජීවනී (ORS), තැඹිලි වතුර, කැඳ, සුප් නිතර ලබාදෙන්න; වෛද්‍ය උපදෙස් නොමැතිව අත්බෙහෙත් භාවිත නොකරන්න.",
                        "අන් අය ආරක්ෂා කරන්න: උණ රෝගියා දිවා කාලයේද මදුරු දැලක් යට තබන්න.",
                        "අසල්වැසියෙකුටද උණ ඇත්නම් PHI දැනුවත් කරන්න; පාසල හෝ සේවා ස්ථානයද දැනුවත් කරන්න.",
                    ],
                ),
                "ta": LocalizedLessonText(
                    title="அதிக ஆபத்து குழுக்கள் மற்றும் பாதுகாப்பான வீட்டுப் பராமரிப்பு",
                    summary="ஆபத்தான குழுக்களுக்கு உடனடி மருத்துவக் கண்காணிப்பு, நீர்ச்சத்து மற்றும் நுளம்பு வலை பாதுகாப்பு.",
                    points=[
                        "அதிக ஆபத்து குழுக்கள்: கைக்குழந்தைகள், சிறுவர்கள், கர்ப்பிணிகள், முதியோர், நீரிழிவு/இதய/சிறுநீரக நோயாளிகள் மற்றும் முன்பு டெங்கு வந்தவர்கள்.",
                        "நீர்ச்சத்து: ORS, இளநீர், கஞ்சி, சூப் அடிக்கடி வழங்கவும்; மருத்துவர் அறிவுரையின்றி மூலிகை அல்லது ஊசி மருந்துகள் வேண்டாம்.",
                        "மற்றவர்களைப் பாதுகாக்கவும்: நோயாளி பகலிலும் நுளம்பு வலையின் கீழ் ஓய்வெடுக்க வேண்டும்.",
                        "அண்டை வீட்டிலும் காய்ச்சல் இருந்தால் PHI-க்கு தெரிவிக்கவும்; பாடசாலை அல்லது பணியிடத்திற்கும் அறிவிக்கவும்.",
                    ],
                ),
            },
        ),
    ]


SPECIES_SEED: tuple[SpeciesSeed, ...] = (
    SpeciesSeed(
        species="Aedes aegypti",
        is_dengue_vector=True,
        role={
            "en": "Main dengue vector, mostly urban and indoor",
            "si": "ප්‍රධාන ඩෙංගු වාහකයා (නාගරික සහ ගෘහස්ථ)",
            "ta": "முக்கிய டெங்கு கடத்தி (நகர்ப்புறம் மற்றும் வீட்டினுள்)",
        },
        recognise={
            "en": "Black with white lyre-shaped markings on back; white bands on legs",
            "si": "කළු පැහැති සිරුරේ පිටුපස සුදු වීණා හැඩයේ සලකුණු; කකුල්වල සුදු ඉරි",
            "ta": "கருப்பு உடலில் முதுகில் வெள்ளை யாழ் வடிவ குறிகள்; கால்களில் வெள்ளை பட்டைகள்",
        },
    ),
    SpeciesSeed(
        species="Aedes albopictus",
        is_dengue_vector=True,
        role={
            "en": "Secondary dengue vector, gardens and semi-urban",
            "si": "දෙවන ඩෙංගු වාහකයා (ගෙවතු සහ අර්ධ-නාගරික)",
            "ta": "இரண்டாம் டெங்கு கடத்தி (தோட்டங்கள் மற்றும் புறநகர்)",
        },
        recognise={
            "en": "Single straight white stripe down middle of back; white-banded legs",
            "si": "පිට මැද තනි සුදු ඉරක්; කකුල්වල සුදු පටි",
            "ta": "முதுகின் நடுவில் ஒரே ஒரு வெள்ளைக் கோடு; வெள்ளைப் பட்டை கால்கள்",
        },
    ),
    SpeciesSeed(
        species="Culex quinquefasciatus",
        is_dengue_vector=False,
        role={
            "en": "Nuisance & filariasis vector — NOT dengue",
            "si": "බරවා වාහකයා — ඩෙංගු වාහකයෙක් නොවේ",
            "ta": "யானைக்கால் நோய் கடத்தி — டெங்கு கடத்தி அல்ல",
        },
        recognise={
            "en": "Plain brown, no white bands; breeds in dirty drain water",
            "si": "තනි දුඹුරු පැහැය, සුදු ඉරි නැත; අපිරිසිදු කාණු ජලයේ බෝවේ",
            "ta": "வெற்று பழுப்பு நிறம், வெள்ளைப் பட்டை இல்லை; அழுக்கு வடிகாலில் பெருகும்",
        },
    ),
    SpeciesSeed(
        species="Anopheles",
        is_dengue_vector=False,
        role={
            "en": "Malaria vector (Sri Lanka certified malaria-free since 2016)",
            "si": "මැලේරියා වාහකයා (2016 සිට ශ්‍රී ලංකාව මැලේරියාවෙන් තොරයි)",
            "ta": "மலேரியா கடத்தி (2016 முதல் இலங்கை மலேரியா அற்ற நாடு)",
        },
        recognise={
            "en": "Rests with abdomen angled upward; breeds in clean slow-moving water",
            "si": "උදරය ඉහළට ඔසවාගෙන වසයි; පිරිසිදු සෙමින් ගලන ජලයේ බෝවේ",
            "ta": "வயிறு மேல்நோக்கி நிற்கும் வகையில் அமரும்; மெதுவாக ஓடும் சுத்தமான நீரில் பெருகும்",
        },
    ),
)

MYTH_FACT_SEED: tuple[MythFactSeed, ...] = (
    MythFactSeed(
        id="mf-papaya",
        verdict="myth",
        statement={
            "en": "Papaya leaf juice is a proven cure for dengue.",
            "si": "පැපොල් කොළ යුෂ ඩෙංගු සඳහා තහවුරු කළ ඖෂධයකි.",
            "ta": "பப்பாளி இலைச் சாறு டெங்குவிற்கு நிரூபிக்கப்பட்ட மருந்து.",
        },
        explanation={
            "en": "Myth: Papaya leaf juice is NOT a proven cure and can worsen vomiting. Follow medical hydration and blood-count monitoring.",
            "si": "මිථ්‍යාවකි: පැපොල් කොළ යුෂ ඩෙංගු සුව කරන බව විද්‍යාත්මකව තහවුරු වී නැත; වමනය වැඩි කළ හැක. වෛද්‍ය උපදෙස් අනුගමනය කරන්න.",
            "ta": "தவறான நம்பிக்கை: பப்பாளி இலைச் சாறு நிரூபிக்கப்பட்ட மருந்து அல்ல; வாந்தியை அதிகரிக்கலாம். மருத்துவர் அறிவுரையைப் பின்பற்றவும்.",
        },
    ),
    MythFactSeed(
        id="mf-fever-drop",
        verdict="myth",
        statement={
            "en": "Once the fever goes down on Day 4, the danger of dengue is over.",
            "si": "දින 4 දී උණ බැස ගිය පසු ඩෙංගු අවදානම අවසන්ය.",
            "ta": "4 ஆம் நாளில் காய்ச்சல் குறைந்தவுடன் டெங்கு ஆபத்து முடிந்துவிட்டது.",
        },
        explanation={
            "en": "Myth: The Critical Phase (plasma leakage) often starts JUST as fever falls around Days 3–7. Watch closely for warning signs.",
            "si": "මිථ්‍යාවකි: අවදානම් අවධිය (ප්ලාස්මා කාන්දුව) බොහෝවිට ආරම්භ වන්නේ උණ බසින දින 3–7 අතරය.",
            "ta": "தவறான நம்பிக்கை: ஆபத்தான நிலை (பிளாஸ்மா கசிவு) காய்ச்சல் குறையும் 3–7 நாட்களிலேயே தொடங்கும்.",
        },
    ),
    MythFactSeed(
        id="mf-scrub-walls",
        verdict="fact",
        statement={
            "en": "You must scrub the inside walls of water containers, not just pour the water out.",
            "si": "ජලය ඉවත් කිරීම පමණක් නොව භාජනවල ඇතුළු බිත්තිද අතුල්ලා සේදිය යුතුය.",
            "ta": "நீரை ஊற்றுவது மட்டும் போதாது; பாத்திரத்தின் உள்பக்கச் சுவர்களைத் தேய்த்துக் கழுவ வேண்டும்.",
        },
        explanation={
            "en": "Fact: Female Aedes glue eggs to container walls just above the waterline. Dry eggs survive months and hatch when refilled.",
            "si": "සත්‍යයකි: ඊඩිස් බිත්තර භාජන බිත්තිවල ඇලී වියළිව මාස ගණනක් පවතී; නැවත ජලය පිරුණු විට පුපුරයි.",
            "ta": "உண்மை: ஏடிஸ் முட்டைகள் சுவரில் ஒட்டி பல மாதங்கள் உலர்ந்து உயிர்வாழும்; மீண்டும் நீர் நிரம்பியதும் பொரிக்கும்.",
        },
    ),
    MythFactSeed(
        id="mf-nsaids",
        verdict="fact",
        statement={
            "en": "Aspirin, ibuprofen, and diclofenac must be avoided when dengue is suspected.",
            "si": "ඩෙංගු සැක කරන විට ඇස්පිරින්, අයිබියුප්‍රොෆෙන් සහ ඩයික්ලොෆෙනැක් ගැනීම අනතුරුදායකයි.",
            "ta": "டெங்கு சந்தேகிக்கப்படும் போது ஆஸ்பிரின், ஐபுப்ரோஃபன் மற்றும் டைக்ளோஃபெனாக் தவிர்க்க வேண்டும்.",
        },
        explanation={
            "en": "Fact: NSAIDs increase bleeding risk in dengue. Use only doctor-advised paracetamol for fever.",
            "si": "සත්‍යයකි: එම ඖෂධ අභ්‍යන්තර රුධිර වහනය වැඩි කරයි. වෛද්‍ය උපදෙස් මත පැරසිටමෝල් පමණක් ගන්න.",
            "ta": "உண்மை: இவை இரத்தப்போக்கு அபாயத்தை அதிகரிக்கும். காய்ச்சலுக்கு பாராசிட்டமோல் மட்டுமே பயன்படுத்தவும்.",
        },
    ),
)

# Reviewed 6-category Fix-Card Library (used in Phase 4 Education & reused in Phase 9 AI Finder)
FIX_CARDS_SEED: tuple[FixCardSeed, ...] = (
    FixCardSeed(
        fix_key="discarded_containers",
        category={
            "en": "Discarded containers",
            "si": "ඉවතලන භාජන",
            "ta": "நிராகரிக்கப்பட்ட கொள்கலன்கள்",
        },
        examples={
            "en": "Tyres, coconut shells, yoghurt cups, bottles, buckets",
            "si": "ටයර්, තැඹිලි/පොල් කෝම්බ, යෝගට් කෝප්ප, බෝතල්, බාල්දි",
            "ta": "டயர்கள், இளநீர்/தேங்காய் சிரட்டை, யோகர்ட் கோப்பை, பாட்டில்கள்",
        },
        action_fix={
            "en": "Empty, scrub, turn upside down, dispose safely, or store under dry cover.",
            "si": "ජලය ඉවත් කර, අතුල්ලා සෝදා, උඩු යටිකුරු කර වියළි සෙවණේ තබන්න හෝ ඉවත් කරන්න.",
            "ta": "நீரை அகற்றி, தேய்த்து, கவிழ்த்து உலர்ந்த இடத்தில் வைக்கவும் அல்லது பாதுகாப்பாக அப்புறப்படுத்தவும்.",
        },
    ),
    FixCardSeed(
        fix_key="water_storage",
        category={
            "en": "Water storage",
            "si": "ජල ගබඩා භාජන",
            "ta": "நீர் சேமிப்பு",
        },
        examples={
            "en": "Open barrels, tanks without lids, flower vases, plant saucers",
            "si": "විවෘත බැරල්, පියන් නැති ටැංකි, මල් බඳුන්, පෝච්චි තැටි",
            "ta": "திறந்த பீப்பாய்கள், மூடியற்ற தொட்டிகள், பூச்சாடிகள், பூச்சட்டி தட்டுகள்",
        },
        action_fix={
            "en": "Cover tightly with mosquito-proof lids, change water weekly, and scrub inner walls.",
            "si": "මදුරුවන් නොයන සේ තදින් වසන්න, සතිපතා ජලය මාරු කර ඇතුළු බිත්ති අතුල්ලා සෝදන්න.",
            "ta": "இறுக்கமாக மூடி வைக்கவும், வாரந்தோறும் நீரை மாற்றி உள்பக்கச் சுவர்களைத் தேய்த்துக் கழுவவும்.",
        },
    ),
    FixCardSeed(
        fix_key="roof_drainage",
        category={
            "en": "Roof & drainage",
            "si": "වහල සහ වැහි පීලි",
            "ta": "கூரை மற்றும் வடிகால்",
        },
        examples={
            "en": "Blocked tile roof gutters, roof valleys, air-conditioner trays",
            "si": "අවහිර වූ උළු වහල පීලි, කොන්ක්‍රීට් වහල සහ AC ජල තැටි",
            "ta": "அடைபட்ட கூரை வடிகால்கள், AC நீர் தட்டுகள்",
        },
        action_fix={
            "en": "Clear fallen leaves and debris so rainwater flows freely without pooling.",
            "si": "වියළි කොළ සහ කසළ ඉවත් කර වැසි ජලය නොරැඳී බැස යෑමට සලස්වන්න.",
            "ta": "இலைகள் மற்றும் குப்பைகளை அகற்றி மழைநீர் தேங்காமல் ஓடச் செய்யவும்.",
        },
    ),
    FixCardSeed(
        fix_key="ground_water",
        category={
            "en": "Ground water",
            "si": "බිම රැඳෙන ජලය",
            "ta": "தரையில் தேங்கும் நீர்",
        },
        examples={
            "en": "Blocked drains, puddles, uneven concrete slabs, construction pits",
            "si": "අවහිර වූ කාණු, වළවල්, අසමතල කොන්ක්‍රීට් තට්ටු, ඉදිකිරීම් වළවල්",
            "ta": "அடைபட்ட வடிகால்கள், குட்டைகள், கட்டுமானக் குழிகள்",
        },
        action_fix={
            "en": "Drain standing water, fill low spots with earth/sand, and level uneven concrete.",
            "si": "රැඳුණු ජලය බැස යෑමට සලස්වා වළවල් පස්/වැලි වලින් පුරවා සමතලා කරන්න.",
            "ta": "தேங்கிய நீரை வடித்து, பள்ளங்களை மண்/மணலால் நிரப்பி சமப்படுத்தவும்.",
        },
    ),
    FixCardSeed(
        fix_key="natural_sites",
        category={
            "en": "Natural holders",
            "si": "ස්වභාවික ස්ථාන",
            "ta": "இயற்கை இடங்கள்",
        },
        examples={
            "en": "Tree holes, bamboo stumps, bromeliads, leaf axils",
            "si": "ගස් බෙන, උණ කඳන්, බ්‍රොමීලියාඩ් සහ පත්‍ර අතර",
            "ta": "மரப் பொந்துகள், மூங்கில் குழாய்கள், இலை இடுக்குகள்",
        },
        action_fix={
            "en": "Fill tree holes and bamboo stumps with sand or soil; trim water-holding plants.",
            "si": "ගස් බෙන සහ උණ කඳන් වැලි වලින් පුරවන්න; ජලය රැඳෙන පැළ කප්පාදු කරන්න.",
            "ta": "மரப் பொந்துகள் மற்றும் மூங்கில் குழாய்களை மணலால் நிரப்பி, செடிகளை ஒழுங்குபடுத்தவும்.",
        },
    ),
    FixCardSeed(
        fix_key="site_specific",
        category={
            "en": "Site-specific hazards",
            "si": "විශේෂ පරිශ්‍ර ස්ථාන",
            "ta": "சிறப்பு இடங்கள்",
        },
        examples={
            "en": "Construction sumps, lift pits, unused toilets, ornamental fountains",
            "si": "ඉදිකිරීම් ජල ටැංකි, විදුලි සෝපාන වළවල්, භාවිත නොකරන වැසිකිළි",
            "ta": "கட்டுமானத் தொட்டிகள், லிஃப்ட் குழிகள், பயன்படுத்தப்படாத கழிப்பறைகள்",
        },
        action_fix={
            "en": "Pump out regularly, seal covers tightly, or treat with larvicide as advised by your PHI.",
            "si": "නිතර ජලය පොම්ප කර ඉවත් කරන්න, තදින් වසන්න හෝ PHI උපදෙස් පරිදි ප්‍රතිකාර කරන්න.",
            "ta": "நீரை அடிக்கடி வெளியேற்றவும், இறுக்கமாக மூடவும் அல்லது PHI ஆலோசனைப்படி சிகிச்சை அளிக்கவும்.",
        },
    ),
)

QUIZZES_SEED: tuple[QuizSeed, ...] = (
    QuizSeed(
        quiz_id="quiz-prevention-v1",
        track=ContentTrack.MOSQUITO_PREVENTION,
        title={
            "en": "Mosquito & Prevention Check",
            "si": "මදුරු නිවාරණ දැනුම පරීක්ෂාව",
            "ta": "நுளம்பு தடுப்பு அறிவுத் தேர்வு",
        },
        questions=(
            QuizQuestionSeed(
                question_id="q1-biting-time",
                correct_index=1,
                prompt={
                    "en": "When do dengue-carrying Aedes mosquitoes mainly bite?",
                    "si": "ඩෙංගු වාහක ඊඩිස් මදුරුවන් ප්‍රධාන වශයෙන් දෂ්ට කරන්නේ කවදාද?",
                    "ta": "டெங்கு பரப்பும் ஏடிஸ் நுளம்புகள் முக்கியமாக எப்போது கடிக்கும்?",
                },
                options={
                    "en": [
                        "Only at midnight",
                        "Daylight hours (peaking early morning & late afternoon, plus indoors)",
                        "Only during dry months",
                    ],
                    "si": [
                        "මධ්‍යම රාත්‍රියේ පමණි",
                        "දිවා කාලයේ (උදෑසන සහ සවස වැඩිපුර, නිවස තුළද)",
                        "වියළි මාසවල පමණි",
                    ],
                    "ta": [
                        "நள்ளிரவில் மட்டுமே",
                        "பகல் நேரத்தில் (அதிகாலை மற்றும் மாலை, வீட்டிற்குள்ளும்)",
                        "வறண்ட மாதங்களில் மட்டுமே",
                    ],
                },
                explanation={
                    "en": "Aedes mosquitoes are daytime biters with peaks in early morning and late afternoon.",
                    "si": "ඊඩිස් මදුරුවන් දිවා කාලයේ (විශේෂයෙන් උදෑසන සහ සවස) දෂ්ට කරයි.",
                    "ta": "ஏடிஸ் நுளம்புகள் பகலில், குறிப்பாக அதிகாலை மற்றும் மாலையில் கடிக்கும்.",
                },
            ),
            QuizQuestionSeed(
                question_id="q2-scrubbing",
                correct_index=2,
                prompt={
                    "en": "Why is pouring water out of a bucket NOT enough to stop Aedes breeding?",
                    "si": "බාල්දියක ජලය ඉවත් කිරීම පමණක් මදුරු බෝවීම වැළැක්වීමට ප්‍රමාණවත් නොවන්නේ ඇයි?",
                    "ta": "வாளியிலிருந்து நீரை ஊற்றுவது மட்டும் நுளம்பு பெருக்கத்தைத் தடுக்க போதாது ஏன்?",
                },
                options={
                    "en": [
                        "Adult mosquitoes swim inside buckets",
                        "Mosquitoes lay eggs only in soil",
                        "Aedes eggs stick to the inner wall above the waterline and survive dry for months",
                    ],
                    "si": [
                        "වැඩිහිටි මදුරුවන් ජලයේ පිහිනන නිසා",
                        "මදුරුවන් පසෙහි පමණක් බිත්තර දමන නිසා",
                        "ඊඩිස් බිත්තර භාජන බිත්තිවල ඇලී වියළිව මාස ගණනක් පවතින නිසා",
                    ],
                    "ta": [
                        "முதிர் நுளம்புகள் நீரில் நீந்தும் என்பதால்",
                        "நுளம்புகள் மண்ணில் மட்டுமே முட்டையிடும் என்பதால்",
                        "ஏடிஸ் முட்டைகள் சுவரில் ஒட்டி பல மாதங்கள் உலர்ந்து உயிர்வாழும் என்பதால்",
                    ],
                },
                explanation={
                    "en": "Scrubbing the inner container wall removes glued eggs that would otherwise hatch on the next rain.",
                    "si": "ඇතුළු බිත්ති අතුල්ලා සේදීමෙන් ඇලී ඇති බිත්තර ඉවත් වේ.",
                    "ta": "உள்பக்கச் சுவரைத் தேய்த்துக் கழுவுவதால் ஒட்டிய முட்டைகள் அகற்றப்படும்.",
                },
            ),
        ),
    ),
    QuizSeed(
        quiz_id="quiz-illness-v1",
        track=ContentTrack.DENGUE_ILLNESS,
        title={
            "en": "Dengue Safety & Warning Signs Check",
            "si": "ඩෙංගු ආරක්ෂාව සහ අනතුරුදායක ලක්ෂණ පරීක්ෂාව",
            "ta": "டெங்கு பாதுகாப்பு மற்றும் அபாய அறிகுறிகள் தேர்வு",
        },
        questions=(
            QuizQuestionSeed(
                question_id="q3-fever-med",
                correct_index=0,
                prompt={
                    "en": "Which fever medicine is safe to use (per doctor/label) if dengue is suspected?",
                    "si": "ඩෙංගු සැක කරන විට ආරක්ෂිතව භාවිත කළ හැකි උණ ඖෂධය කුමක්ද?",
                    "ta": "டெங்கு சந்தேகிக்கப்படும் போது பாதுகாப்பான காய்ச்சல் மருந்து எது?",
                },
                options={
                    "en": ["Paracetamol only", "Ibuprofen", "Aspirin or diclofenac"],
                    "si": ["පැරසිටමෝල් පමණි", "අයිබියුප්‍රොෆෙන්", "ඇස්පිරින් හෝ ඩයික්ලොෆෙනැක්"],
                    "ta": ["பாராசிட்டமோல் மட்டுமே", "ஐபுப்ரோஃபன்", "ஆஸ்பிரின் அல்லது டைக்ளோஃபெனாக்"],
                },
                explanation={
                    "en": "Always use paracetamol only and avoid NSAIDs (aspirin, ibuprofen, diclofenac) due to bleeding risk.",
                    "si": "රුධිර වහන අවදානම නිසා පැරසිටමෝල් පමණක් ගන්න.",
                    "ta": "இரத்தப்போக்கு அபாயத்தைத் தவிர்க்க பாராசிட்டமோல் மட்டுமே பயன்படுத்தவும்.",
                },
            ),
            QuizQuestionSeed(
                question_id="q4-warning-sign",
                correct_index=2,
                prompt={
                    "en": "Which of the following is an emergency warning sign requiring immediate hospital care?",
                    "si": "වහාම රෝහල් ප්‍රතිකාර අවශ්‍ය වන හදිසි අනතුරුදායක ලක්ෂණය කුමක්ද?",
                    "ta": "உடனடி வைத்தியசாலை சிகிச்சை தேவைப்படும் அவசர அபாய அறிகுறி எது?",
                },
                options={
                    "en": [
                        "Good appetite on Day 8",
                        "Drinking plenty of ORS and passing clear urine regularly",
                        "Severe abdominal pain, persistent vomiting, or very little urine for 6+ hours",
                    ],
                    "si": [
                        "දින 8 දී හොඳින් ආහාර ගැනීම",
                        "නිතර දියර පානය කර පැහැදිලි මුත්‍රා පිටවීම",
                        "තද බඩේ කැක්කුම, නොනවත්වා වමනය හෝ පැය 6+ මුත්‍රා අඩුවීම",
                    ],
                    "ta": [
                        "8 ஆம் நாளில் நல்ல பசி",
                        "அடிக்கடி ORS குடித்து சீராக சிறுநீர் கழித்தல்",
                        "கடுமையான வயிற்று வலி, தொடர் வாந்தி அல்லது 6+ மணிநேரம் குறைந்த சிறுநீர்",
                    ],
                },
                explanation={
                    "en": "Severe abdominal pain, persistent vomiting, bleeding, or <6h urine output require urgent hospital care (1990).",
                    "si": "තද බඩේ කැක්කුම, වමනය, ලේ ගැලීම හෝ පැය 6+ මුත්‍රා අඩුවීම හදිසි රෝහල් අවස්ථාවකි (1990).",
                    "ta": "கடுமையான வயிற்று வலி, தொடர் வாந்தி அல்லது 6+ மணிநேரம் குறைந்த சிறுநீர் உடனடி வைத்தியசாலை அவசரமாகும் (1990).",
                },
            ),
        ),
    ),
)
