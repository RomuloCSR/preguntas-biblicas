#!/usr/bin/env python3
# HISTÓRICO: correções já aplicadas em dados/perguntas-en (03/12/2026). Fica só como registro; rodar de novo não muda nada.
# O gerador e o conferidor do site não usam este script.
"""Aplica as correções da revisão GPT (03/12/2026) em dados/perguntas-en. Idempotente.
Cada item: id -> campos novos. "o1"/"o2"/"o3" = troca só aquela opção (1 = A)."""
import glob
import json
import os

from web import RAIZ

N = "GPT review 03/12/2026: "
MUDA = {
    # livros 01-17
    "EXO-001": {"question": "Why did the midwives keep the baby boys alive?"},
    "LEV-016": {"question": "What was an Israelite to do in the presence of the elderly?"},
    "LEV-023": {"question": "What rest was the land to have in the seventh year?"},
    "NUM-028": {"question": "What must a man do when he makes a vow to the LORD?"},
    "DEU-004": {"o3": "When they searched for him with all their heart and all their soul"},
    "DEU-013": {"o1": "Open your hand to your poor and needy brother"},
    "JOS-028": {"question": "Why did Joshua tell the people to be very careful?"},
    "JDG-004": {"o3": "Because their groaning grieved him"},
    "RUT-008": {"o2": "To pull out some grain from the bundles for her and leave it"},
    "1SA-016": {"o1": "Nothing can stop the LORD from saving, whether by many or by few"},
    "2SA-001": {"o3": "He mourned for them with a song of lament"},
    "2SA-010": {"o2": "David’s own offspring"},
    "2SA-018": {"o1": "He provides a way for the banished person not to be an outcast from him"},
    "1CH-013": {"lesson": "Read 1 Chronicles 14 and see that David’s kingdom was highly exalted for the sake of God’s people, Israel."},
    "2CH-022": {"o3": "It was lifted up in pride, so that he acted corruptly"},
    "2CH-027": {"o2": "The one with us is greater than the one with him"},
    "EZR-001": {"question": "Whose spirit did the LORD stir up in the first year of Cyrus king of Persia?"},
    "EZR-018": {"question": "How did God help those who left the river Ahava?"},
    "EST-014": {"o1": "Nothing had been done for him"},
    "EST-018": {"question": "How did the month change for the Jews, according to the text?"},
    # livros 18-39
    "JOB-016": {"o2": "No, it can’t be gotten for gold, and silver can’t be weighed for its price"},
    "PSA-003": {"o1": "God’s handiwork"},
    "PRO-009": {"question": "Which small animal should a lazy person consider in order to be wise?",
                "lesson": "Read Proverbs 6 and see what the ant teaches the lazy person."},
    "PRO-030": {"question": "According to Proverbs 31:30, what kind of woman will be praised?",
                "lesson": "Read Proverbs 31 and see the portrait of the worthy woman."},
    "ECC-014": {"o2": "Slowly and unwillingly"},
    "ISA-027": {"o1": "It will not return to him void (empty)"},
    "JER-008": {"o3": "A sackcloth garment"},
    "JER-016": {"o1": "Two almond branches"},
    "JER-018": {"lesson": "Read Jeremiah 28 and see what the LORD said about the bars of wood and of iron."},
    "JER-022": {"question": "According to Jeremiah 31:3, with what kind of love does the LORD say he has loved his people?"},
    "LAM-009": {"question": "What did the LORD say when his people called on him, according to Lamentations 3:57?"},
    "EZK-010": {"o1": "None of his words would be deferred (delayed) any more",
                "lesson": "None of the LORD’s words would be delayed any more, and the word spoken would be performed. Read Ezekiel 12 and see."},
    "DAN-010": {"o1": "He is able to abase (humble) those who walk in pride"},
    "HOS-003": {"question": "In Hosea 2:14, God speaks of his unfaithful people as “her.” What does he say he will do after bringing her into the wilderness?",
                "lesson": "God allures his unfaithful people and speaks tenderly to her. Read Hosea 2 and see God’s love."},
    "HOS-016": {"o1": "Because he is God, and not man"},
    "OBA-004": {"o1": "The violence done to his brother Jacob"},
    "OBA-005": {"options": ["It will be forgiven without change", "Its deeds will return upon its own head", "It will be the greatest of the nations"]},
    "MIC-003": {"o1": "One who would prophesy of wine and strong drink"},
    "MIC-016": {"question": "What does the LORD require of you, according to Micah 6:8?",
                "o1": "Thousands of rams and tens of thousands of rivers of oil"},
    "NAM-007": {"o2": "His yoke"},
    "NAM-010": {"lesson": "The people of Nineveh flee away. Read Nahum 2 and see what they cry."},
    "HAB-002": {"o3": "A work you will not believe, even when it is told to you"},
    "HAB-010": {"lesson": "Habakkuk prays, “Renew your work in the middle of the years.” Read Habakkuk 3 and see his prayer."},
    "ZEP-005": {"question": "Why would Moab and Ammon be punished?"},
    "ZEP-011": {"question": "According to Zephaniah 3:12, what kind of people will the LORD leave among his people?"},
    "ZEP-012": {"question": "According to Zephaniah 3:17, what will the LORD do with his people?"},
    "ZEC-011": {"lesson": "They turned their backs and stopped their ears. Read Zechariah 7 and see what happened afterward."},
    "MAL-011": {"lesson": "The sun of righteousness will rise with healing in its wings. Read Malachi 4 and see how they will leap like calves."},
    # livros 40-66
    "JHN-008": {"o2": "Arise, take up your mat, and walk"},
    "JHN-009": {"lesson": "Read John 6 and see what Jesus did with the little food that boy had."},
    "ROM-018": {"question": "Why were the Scriptures written in the past?"},
    "1CO-009": {"question": "Using runners in a race as an example, how does Paul say we should run?"},
    "1CO-010": {"question": "What does God, who is faithful, provide along with temptation?"},
    "COL-011": {"question": "What does Paul call Luke?"},
    "2TH-003": {"question": "Which day does Paul say they should not think had already come?"},
    "2TH-004": {"question": "According to the text, what will come before that day?"},
    "1TI-003": {"o1": "A blasphemer, a persecutor, and an insolent man"},
    "PHM-001": {"question": "Where did the assembly mentioned in the letter to Philemon meet?"},
    "JAS-003": {"question": "What is a person who asks while doubting like?"},
    "1JN-007": {"o2": "Because his deeds were evil and his brother’s deeds were righteous"},
    "1JN-009": {"question": "What sign does John give for recognizing the Spirit of God?"},
    "JUD-006": {"question": "On what should the beloved build themselves up as they pray in the Holy Spirit?"},
}


def main():
    feitos = set()
    for f in sorted(glob.glob(os.path.join(RAIZ, "dados", "perguntas-en", "*.json"))):
        lista = json.load(open(f, encoding="utf-8"))
        mudou = False
        for q in lista:
            m = MUDA.get(q["id"])
            if not m:
                continue
            for k, v in m.items():
                if k.startswith("o") and k[1:].isdigit():
                    q["options"][int(k[1]) - 1] = v
                else:
                    q[k] = v
            nota = N + "English wording made simpler/more natural (same Bible fact)."
            if q["id"] == "MAL-011":
                nota = N + "lesson now uses the verse words 'its wings' and 'leap like calves'."
            if q["id"] == "JOB-016":
                nota = N + "right answer now covers gold and silver, as the question asks."
            old = q.get("note", "")
            if N not in old:
                q["note"] = (old + " | " if old else "") + nota
            feitos.add(q["id"])
            mudou = True
        if mudou:
            with open(f, "w", encoding="utf-8", newline="\n") as fh:
                json.dump(lista, fh, ensure_ascii=False, indent=1)
                fh.write("\n")
    falta = set(MUDA) - feitos
    print("aplicadas", len(feitos), "faltando", sorted(falta))


if __name__ == "__main__":
    main()
