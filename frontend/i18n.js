const messages = {
"backendUnreachable":["Could not reach the backend. Start it from the repository root with: python -m uvicorn backend.main:app — then retry. Your inputs are preserved. Backend URL:", "تعذّر الوصول إلى الباك إند. شغّله من جذر المستودع بالأمر: python -m uvicorn backend.main:app ثم أعد المحاولة. مدخلاتك محفوظة. عنوان الباك إند:"],
"serviceUnavailable":["The backend is running but a required service is unavailable (for example, no Gemini API key on the server, or the database cannot be read). Server message:", "الباك إند يعمل لكن خدمة مطلوبة غير متاحة (مثلًا مفتاح Gemini غير مضبوط على الخادم أو تعذّر قراءة قاعدة البيانات). رسالة الخادم:"],
"validationError":["The backend rejected the input. Check the highlighted fields (each field is limited to 4,000 characters; data source to 1,000).", "رفض الباك إند المدخلات. راجع الحقول المحددة (الحد 4000 حرف لكل حقل و1000 لمصدر البيانات)."],
"healthChecking":["Checking backend connection…", "جارٍ فحص الاتصال بالباك إند…"],
"healthOk":["Backend connected (database available, Gemini key configured):", "الباك إند متصل (قاعدة البيانات متاحة ومفتاح Gemini مضبوط):"],
"healthNoKey":["Backend connected, but no Gemini API key is configured on the server. Live investigations will return an error:", "الباك إند متصل لكن مفتاح Gemini غير مضبوط على الخادم، فالتحقيقات المباشرة سترجع خطأ:"],
"healthDown":["Backend not reachable. Live mode needs: python -m uvicorn backend.main:app —", "الباك إند غير متاح. الوضع المباشر يحتاج: python -m uvicorn backend.main:app —"],
"apiStatus":["Backend outcome", "نتيجة الباك إند"],
"api_answered":["Answered — validated report and computed cause", "تمت الإجابة — تقرير مُتحقق منه وسبب محسوب"],
"api_failed":["Failed — no cause is presented", "فشل — لا يُعرض سبب"],
"api_needs_context":["Needs more context", "يحتاج معلومات إضافية"],
"api_more_checks_needed":["More checks needed — no cause confirmed", "يلزم المزيد من الفحوصات — لا يوجد سبب مؤكد"],
"api_insufficient_evidence":["Insufficient evidence — no cause confirmed", "أدلة غير كافية — لا يوجد سبب مؤكد"],
"api_report_not_verified":["Report not verified — only computed results are shown", "التقرير غير متحقق منه — تُعرض النتائج المحسوبة فقط"],
"executionErrors":["Execution errors", "أخطاء التنفيذ"],
"validationErrors":["Validation errors", "أخطاء التحقق"],
"missingInfo":["Missing information", "معلومات ناقصة"],
"duplicate_rows":["Duplicate rows", "صفوف مكررة"],
"status_then_date":["Status filter, then date range", "فلتر الحالة ثم النطاق الزمني"],
"matching_settings":["Matching settings (no settings difference)", "إعدادات متطابقة (لا فرق في الإعدادات)"],
"liveInputHelp":["Describe the problem, both reports, and their data source. All four text fields are required.","صِف المشكلة والتقريرين ومصدر البيانات. الحقول النصية الأربعة إلزامية."],
"enableDemo":["Demo", "ديمو"],
"reportADetails":["Report A details", "تفاصيل التقرير أ"],
"reportBDetails":["Report B details", "تفاصيل التقرير ب"],
"dataSource":["Data source", "مصدر البيانات"],
"requiredText":["Enter a non-empty text value.", "أدخل نصًا غير فارغ."],
"understandStep":["Understand request", "فهم الطلب"],
"reportStep":["Write and validate report", "كتابة التقرير وفحصه"],
"clarifyStep":["Request more information", "طلب استكمال المعلومات"],
"completeStep":["Complete workflow", "إنهاء المسار"],
"confirmedSteps":["Live stages appear only after the server confirms completion.", "تظهر المراحل المباشرة بعد تأكيد الخادم اكتمالها."],
"attempt":["Investigation attempts", "محاولات التحقيق"],
"moreInfo":["Additional information required", "معلومات إضافية مطلوبة"],
"continueInfo":["Update the fields above with the requested details, then run again. The agent starts a new workflow with the revised inputs.", "حدّث الحقول أعلاه بالتفاصيل المطلوبة ثم أعد التشغيل. يبدأ الوكيل مسارًا جديدًا بالمدخلات المعدّلة."],
"fallback":["Fallback report — model report failed code validation", "تقرير بديل — لم يجتز تقرير النموذج فحص الكود"],
"finalReport":["Final report", "التقرير النهائي"],
"reportValidation":["Report validation", "فحص التقرير"],
"evidenceStatus":["Evidence status", "حالة الأدلة"],
"stopReason":["Investigation stop reason", "سبب إيقاف التحقيق"],
"timeout":["The request timed out. The server may still be finishing the run. Your inputs are preserved.", "انتهت مهلة الطلب. قد يكون الخادم ما زال ينهي التنفيذ. مدخلاتك محفوظة."],
"busy":["Another investigation is still running on the server. Retry after it finishes.", "يوجد تحقيق قيد التنفيذ على الخادم. أعد المحاولة بعد انتهائه."],
"dependencies_unavailable":["The server is missing required Python packages. See the setup instructions.", "تحتاج بيئة الخادم إلى حزم Python المطلوبة. راجع تعليمات التشغيل."],
"unexpectedResponse":["The server returned an unexpected response. Your inputs are preserved.", "أعاد الخادم ردًا غير متوقع. مدخلاتك محفوظة."],
"configuration":["Could not load backend configuration.", "تعذّر تحميل إعدادات الباك إند."],
"agentFailed":["The agent could not complete the workflow. Check the server model configuration and logs.", "تعذّر على الوكيل إكمال المسار. تحقّق من إعداد النموذج وسجل الخادم."],
"demoEvaluationOnly":["Prepared fictional tests run in Demo mode. Enable Demo to evaluate them.", "تعمل الاختبارات الافتراضية المحضّرة في وضع الديمو. فعّل الديمو لتشغيلها."],
"sufficient":["Sufficient", "كافية"],
"insufficient":["Insufficient", "غير كافية"],
"more_checks_needed":["More checks needed", "يلزم المزيد من الفحوصات"],
  "skip": [
    "Skip to content",
    "انتقل إلى المحتوى"
  ],
  "tagline": [
    "Trace the cause behind KPI discrepancies",
    "تتبّع أسباب اختلاف مؤشرات الأداء"
  ],
  "workspace": [
    "Workspace",
    "مساحة العمل"
  ],
  "investigate": [
    "Investigate",
    "التحقيق"
  ],
  "evaluation": [
    "Evaluation",
    "التقييم"
  ],
  "about": [
    "About",
    "عن المشروع"
  ],
  "demo": [
    "Demo mode",
    "وضع تجريبي"
  ],
  "live": [
    "Live mode",
    "وضع مباشر"
  ],
  "dark": [
    "Dark mode",
    "الوضع الداكن"
  ],
  "hero": [
    "Investigate a KPI discrepancy",
    "حقّق في اختلاف مؤشر أداء"
  ],
  "heroCopy": [
    "Compare two reports and trace the difference through checks, source rules, and evidence.",
    "قارن تقريرين وتتبّع الاختلاف عبر الفحوصات وقواعد المصادر والأدلة."
  ],
  "caseInput": [
    "Case input",
    "بيانات الحالة"
  ],
  "choose": [
    "Choose a prepared case or describe your own discrepancy.",
    "اختر حالة محضّرة أو صِف الاختلاف الذي تريد التحقيق فيه."
  ],
  "loadError": [
    "Could not load the prepared cases. Reload the page to retry.",
    "تعذّر تحميل الحالات المحضّرة. أعد تحميل الصفحة للمحاولة."
  ],
  "problem": [
    "Problem description",
    "وصف المشكلة"
  ],
  "placeholder": [
    "Example: Why do the two reports show different order counts for September?",
    "مثال: لماذا يختلف عدد طلبات سبتمبر بين التقريرين؟"
  ],
  "optional": [
    "Optional report details",
    "تفاصيل التقريرين الاختيارية"
  ],
  "kpi": [
    "KPI name",
    "اسم المؤشر"
  ],
  "reportA": [
    "Report A",
    "التقرير أ"
  ],
  "reportB": [
    "Report B",
    "التقرير ب"
  ],
  "dateRange": [
    "Date range",
    "النطاق الزمني"
  ],
  "filters": [
    "Filters",
    "المرشحات"
  ],
  "run": [
    "Run investigation",
    "ابدأ التحقيق"
  ],
  "retry": [
    "Retry",
    "أعد المحاولة"
  ],
  "pipeline": [
    "Investigation pipeline",
    "مراحل التحقيق"
  ],
  "ready": [
    "Ready",
    "جاهز"
  ],
  "running": [
    "Running…",
    "جارٍ التنفيذ…"
  ],
  "completed": [
    "Completed",
    "اكتمل"
  ],
  "failed": [
    "Failed",
    "تعذّر التنفيذ"
  ],
  "done": [
    "Done",
    "اكتمل"
  ],
  "pending": [
    "Pending",
    "في الانتظار"
  ],
  "skipped": [
    "Unavailable",
    "غير متاح"
  ],
  "limitations": [
    "Limitations",
    "القيود"
  ],
  "evaluationCopy": [
    "Compare prepared demo outputs against the editable answer key.",
    "قارن مخرجات الديمو بالإجابات المتوقعة القابلة للتعديل."
  ],
  "evaluationLive": [
    "Compare investigation responses against the editable answer key.",
    "قارن استجابات التحقيق بالإجابات المتوقعة القابلة للتعديل."
  ],
  "runAll": [
    "Run all test cases",
    "شغّل كل حالات الاختبار"
  ],
  "exportCsv": [
    "Export CSV",
    "صدّر CSV"
  ],
  "testProgress": [
    "Test progress",
    "تقدّم الاختبار"
  ],
  "byScenario": [
    "Accuracy by scenario",
    "الدقة حسب الحالة"
  ],
  "testCases": [
    "Test cases",
    "حالات الاختبار"
  ],
  "evaluationNotes": [
    "Notes are saved in this browser. Accuracy scores the expected cause code. Other columns check the supplied evidence and checks.",
    "تُحفظ الملاحظات في هذا المتصفح. تقيس الدقة تطابق رمز السبب المتوقع، وتفحص الأعمدة الأخرى الفحوصات والأدلة."
  ],
  "aboutTitle": [
    "About DataTrace AI",
    "عن DataTrace AI"
  ],
  "scope": [
    "Supported scenarios",
    "الحالات المدعومة"
  ],
  "dataset": [
    "Dataset",
    "مجموعة البيانات"
  ],
  "datasetCopy": [
    "Olist Brazilian E-Commerce. The prepared demo cases use fictional values; the demo does not query the Olist dataset.",
    "مجموعة أوليست للتجارة الإلكترونية في البرازيل. يستخدم الديمو قيماً افتراضية ولا يستعلم من مجموعة أوليست."
  ],
  "pipelineCopy": [
    "The planned workflow retrieves KPI rules, plans and runs predefined read-only checks, and verifies the explanation against available evidence.",
    "يسترجع المسار المخطط قواعد المؤشرات ويخطط فحوصات محددة للقراءة فقط وينفذها، ثم يتحقق من التفسير في ضوء الأدلة المتاحة."
  ],
  "trust": [
    "Using the results",
    "استخدام النتائج"
  ],
  "trustCopy": [
    "Use the output as decision support. Review the source evidence, treat hypotheses as tentative, and investigate gaps in coverage.",
    "استخدم النتائج لدعم القرار. راجع أدلة المصدر وتعامل مع الفرضيات باعتبارها مؤقتة وتحقّق من نقص الأدلة."
  ],
  "team": [
    "Team",
    "الفريق"
  ],
  "teamCopy": [
    "Individual team members have not been listed in the repository.",
    "أسماء أعضاء الفريق غير موثّقة في المستودع."
  ],
  "scopeStep": [
    "Scope validation",
    "التحقق من النطاق"
  ],
  "retrieveStep": [
    "Retrieve rules",
    "استرجاع القواعد"
  ],
  "planStep": [
    "Plan checks",
    "تخطيط الفحوصات"
  ],
  "checksStep": [
    "Run data checks",
    "تشغيل الفحوصات"
  ],
  "verifyStep": [
    "Verify and explain",
    "التحقق والتفسير"
  ],
  "date_range": [
    "Date range",
    "النطاق الزمني"
  ],
  "status_filter": [
    "Status / filter",
    "الحالة والتصفية"
  ],
  "duplicates": [
    "Duplicates",
    "السجلات المكررة"
  ],
  "outside_scope": [
    "Outside scope",
    "خارج النطاق"
  ],
  "supported": [
    "Evidence-supported",
    "مدعوم بالأدلة"
  ],
  "hypothesis": [
    "Hypothesis",
    "فرضية"
  ],
  "insufficient_evidence": [
    "Insufficient evidence",
    "أدلة غير كافية"
  ],
  "out_of_scope": [
    "Out of scope",
    "خارج النطاق"
  ],
  "statusMissing": [
    "Status unavailable",
    "الحالة غير متاحة"
  ],
  "emptyTitle": [
    "Your investigation starts here",
    "ابدأ التحقيق هنا"
  ],
  "emptyCopy": [
    "Run a prepared case or describe a discrepancy. Your verdict, checks, and source evidence will appear here.",
    "شغّل حالة محضّرة أو صِف اختلافًا. ستظهر هنا النتيجة والفحوصات وأدلة المصدر."
  ],
  "demoLimit": [
    "Demo results use prepared, fictional data. Report records are not verified.",
    "تستخدم نتائج الديمو بيانات افتراضية محضّرة. سجلات التقريرين غير متحقّق منها."
  ],
  "initialLimit": [
    "Limitations will be listed when the investigation returns.",
    "ستظهر القيود عند وصول نتيجة التحقيق."
  ],
  "missingLimit": [
    "No limitations were supplied with this result.",
    "لم تُذكر قيود لهذه النتيجة."
  ],
  "inputNeeded": [
    "Enter a problem description or add report details.",
    "أدخل وصف المشكلة أو أضف تفاصيل التقريرين."
  ],
  "scopeMessage": [
    "This request is outside scope. Describe a discrepancy involving dates, status filters, or duplicates.",
    "الطلب خارج النطاق. صِف اختلافًا يتعلق بالتواريخ أو تصفية الحالة أو السجلات المكررة."
  ],
  "requestError": [
    "Could not load the investigation. Retry to run the same request again.",
    "تعذّر تحميل نتيجة التحقيق. استخدم إعادة المحاولة لتشغيل الطلب نفسه."
  ],
  "verdict": [
    "Verdict",
    "النتيجة"
  ],
  "kpiComparison": [
    "KPI comparison",
    "مقارنة المؤشر"
  ],
  "gap": [
    "Absolute difference",
    "الفرق المطلق"
  ],
  "baseline": [
    "% of Report B",
    "٪ من التقرير ب"
  ],
  "checks": [
    "Checks performed",
    "الفحوصات المنفّذة"
  ],
  "evidence": [
    "Evidence",
    "الأدلة"
  ],
  "rules": [
    "Retrieved rules",
    "القواعد المسترجعة"
  ],
  "explanation": [
    "Explanation",
    "التفسير"
  ],
  "noData": [
    "No data supplied.",
    "لا توجد بيانات متاحة."
  ],
  "noCause": [
    "No cause supplied.",
    "لم يُذكر سبب."
  ],
  "insufficientCopy": [
    "The available information does not establish a cause.",
    "المعلومات المتاحة لا تكفي لتحديد السبب."
  ],
  "assumption": [
    "Assumption",
    "افتراض"
  ],
  "copyQuery": [
    "Copy query",
    "انسخ الاستعلام"
  ],
  "copyExplanation": [
    "Copy explanation",
    "انسخ التفسير"
  ],
  "download": [
    "Download JSON",
    "نزّل JSON"
  ],
  "print": [
    "Print / export",
    "اطبع أو صدّر"
  ],
  "copied": [
    "Copied to clipboard.",
    "تم النسخ."
  ],
  "copyError": [
    "Could not copy to the clipboard.",
    "تعذّر النسخ."
  ],
  "raw": [
    "Raw numbers",
    "الأرقام الخام"
  ],
  "pass": [
    "Pass",
    "ناجح"
  ],
  "flagged": [
    "Flagged",
    "رُصد فرق"
  ],
  "inconclusive": [
    "Inconclusive",
    "غير حاسم"
  ],
  "evaluated": [
    "Cases scored",
    "الحالات المقيّمة"
  ],
  "accuracy": [
    "Overall accuracy",
    "الدقة الإجمالية"
  ],
  "insufficientHandled": [
    "Insufficient evidence handled",
    "حالات نقص الأدلة المعالجة"
  ],
  "id": [
    "ID",
    "المعرّف"
  ],
  "scenario": [
    "Scenario",
    "نوع الحالة"
  ],
  "input": [
    "Input summary",
    "ملخّص الإدخال"
  ],
  "expected": [
    "Expected cause",
    "السبب المتوقع"
  ],
  "predicted": [
    "Predicted cause",
    "السبب المستنتج"
  ],
  "correct": [
    "Correct",
    "مطابق"
  ],
  "checksCorrect": [
    "Checks correct",
    "الفحوصات صحيحة"
  ],
  "evidenceSupported": [
    "Explanation supported",
    "التفسير مدعوم"
  ],
  "insufficientCorrect": [
    "Insufficient evidence handled",
    "عولج نقص الأدلة"
  ],
  "notes": [
    "Notes",
    "الملاحظات"
  ],
  "yes": [
    "Yes",
    "نعم"
  ],
  "no": [
    "No",
    "لا"
  ],
  "na": [
    "N/A",
    "لا ينطبق"
  ],
  "testError": [
    "Some test cases could not run.",
    "تعذّر تشغيل بعض حالات الاختبار."
  ],
  "ruleRef": [
    "Rule",
    "قاعدة"
  ],
  "checkRef": [
    "Check",
    "فحص"
  ],
  "contribution": [
    "Gap explained by evidence",
    "الفرق الذي تفسّره الأدلة"
  ],
  "remaining": [
    "Unattributed",
    "غير مفسّر"
  ],
  "check": [
    "Check",
    "فحص"
  ],
  "source": [
    "Source",
    "المصدر"
  ]
};

export const translate = (language, key) => messages[key]?.[language === 'ar' ? 1 : 0] ?? key;
