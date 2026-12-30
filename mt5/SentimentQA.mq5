#property strict
#property version "2.00"
#property description "Review stock news labels and the Tesla syndication case."

input string ReviewFile = "SentimentQA_review.tsv";
input string SummaryFile = "case_summary.tsv";
input string TeslaBrokerSymbol = "TSLA";
input bool StartInTeslaCase = true;

struct ReviewRow
{
   string cells[11];
};

ReviewRow rows[];
int visible[];
int selected = 0;
bool caseOnly;
bool errorsOnly = false;
string summary;
const string Prefix = "SentimentQA_";

bool LoadReview()
{
   int file = FileOpen(ReviewFile, FILE_READ | FILE_ANSI | FILE_TXT | FILE_COMMON);
   if(file == INVALID_HANDLE)
   {
      Print("Could not open ", ReviewFile, " in Common\\Files. Error ", GetLastError());
      return false;
   }
   const string expected = "id\tsplit\tdate\tsource\theadline\treference\tbaseline"
                           "\tcontext\tissue\tsyndication_key\turl";
   if(FileReadString(file) != expected)
   {
      FileClose(file);
      Print("Unexpected review report header.");
      return false;
   }
   string fields[];
   while(!FileIsEnding(file))
   {
      string line = FileReadString(file);
      if(line == "")
         continue;
      if(StringSplit(line, '\t', fields) != 11)
      {
         FileClose(file);
         Print("Malformed review row after ", ArraySize(rows), " records.");
         return false;
      }
      int index = ArraySize(rows);
      if(ArrayResize(rows, index + 1, 64) != index + 1)
      {
         FileClose(file);
         return false;
      }
      for(int column = 0; column < 11; column++)
         rows[index].cells[column] = fields[column];
   }
   FileClose(file);
   return ArraySize(rows) > 0;
}

bool LoadSummary()
{
   int file = FileOpen(SummaryFile, FILE_READ | FILE_ANSI | FILE_TXT | FILE_COMMON);
   if(file == INVALID_HANDLE)
   {
      Print("Could not open ", SummaryFile, " in Common\\Files. Error ", GetLastError());
      return false;
   }
   string header = FileReadString(file);
   string before[], after[];
   int beforeCount = StringSplit(FileReadString(file), '\t', before);
   int afterCount = StringSplit(FileReadString(file), '\t', after);
   FileClose(file);
   if(header != "stage\tcount\tpositive\tneutral\tnegative\tnet_tone_pct" ||
      beforeCount != 6 || afterCount != 6)
   {
      Print("Unexpected case summary format.");
      return false;
   }
   if(before[0] != "1_all_documents" || after[0] != "2_one_per_story")
      return false;
   summary = "TSLA / 02 Jan 2026  |  News syndication audit\n" +
             "All documents: " + before[1] + "  |  Net tone: " + before[5] + "%\n" +
             "One per story: " + after[1] + "  |  Net tone: " + after[5] + "%\n\n";
   return true;
}

bool AddButton(const string key, const string title, const int left, const int width)
{
   string name = Prefix + key;
   if(!ObjectCreate(0, name, OBJ_BUTTON, 0, 0, 0))
      return false;
   ObjectSetInteger(0, name, OBJPROP_XDISTANCE, left);
   ObjectSetInteger(0, name, OBJPROP_YDISTANCE, 10);
   ObjectSetInteger(0, name, OBJPROP_XSIZE, width);
   ObjectSetInteger(0, name, OBJPROP_YSIZE, 24);
   ObjectSetString(0, name, OBJPROP_TEXT, title);
   return true;
}

void ApplyFilter()
{
   int count = 0;
   if(ArrayResize(visible, ArraySize(rows)) != ArraySize(rows))
   {
      ArrayFree(visible);
      selected = 0;
      return;
   }
   for(int index = 0; index < ArraySize(rows); index++)
   {
      if(caseOnly && rows[index].cells[1] != "case")
         continue;
      if(errorsOnly && rows[index].cells[8] == "OK")
         continue;
      visible[count++] = index;
   }
   ArrayResize(visible, count);
   selected = 0;
}

void ShowReview()
{
   ObjectSetString(0, Prefix + "scope", OBJPROP_TEXT, caseOnly ? "All news" : "Tesla case");
   ObjectSetString(0, Prefix + "filter", OBJPROP_TEXT, errorsOnly ? "Show all" : "Review flags");
   string intro = "\n\nStock Sentiment QA\n\n";
   if(caseOnly)
      intro += summary;
   int count = ArraySize(visible);
   if(count == 0)
      Comment(intro, "No matching records.");
   else
   {
      int index = visible[selected];
      Comment(intro, selected + 1, "/", count, "  |  ", rows[index].cells[0],
              "  |  ", rows[index].cells[2], "  |  ", rows[index].cells[3],
              "\n\n", rows[index].cells[4],
              "\n\nReference: ", rows[index].cells[5],
              "\nBaseline: ", rows[index].cells[6],
              "\nContext: ", rows[index].cells[7],
              "\n", rows[index].cells[8], "  |  Story key: ", rows[index].cells[9],
              "\n\nSource: ", rows[index].cells[10]);
   }
   ChartRedraw();
}

int OnInit()
{
   ArrayFree(rows);
   if(!LoadReview() || !LoadSummary())
      return INIT_FAILED;
   if(!AddButton("prev", "Previous", 10, 78) || !AddButton("next", "Next", 94, 65) ||
      !AddButton("scope", "All news", 165, 90) || !AddButton("filter", "Review flags", 261, 105))
      return INIT_FAILED;
   if(_Symbol == TeslaBrokerSymbol)
   {
      datetime date = D'2026.01.02 00:00';
      if(ObjectCreate(0, Prefix + "release", OBJ_VLINE, 0, date, 0))
         ObjectSetInteger(0, Prefix + "release", OBJPROP_COLOR, clrDarkOrange);
   }
   caseOnly = StartInTeslaCase;
   ApplyFilter();
   ShowReview();
   return INIT_SUCCEEDED;
}

void OnChartEvent(const int id, const long &lparam, const double &dparam, const string &sparam)
{
   if(id != CHARTEVENT_OBJECT_CLICK)
      return;
   if(sparam == Prefix + "prev")
   {
      if(selected > 0)
         selected--;
   }
   else if(sparam == Prefix + "next")
   {
      if(selected + 1 < ArraySize(visible))
         selected++;
   }
   else if(sparam == Prefix + "scope")
   {
      caseOnly = !caseOnly;
      ApplyFilter();
   }
   else if(sparam == Prefix + "filter")
   {
      errorsOnly = !errorsOnly;
      ApplyFilter();
   }
   else
      return;
   ObjectSetInteger(0, sparam, OBJPROP_STATE, false);
   ShowReview();
}

void OnDeinit(const int reason)
{
   ObjectsDeleteAll(0, Prefix);
   Comment("");
}
