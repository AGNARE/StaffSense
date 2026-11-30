$ErrorActionPreference = 'Stop'
$docx = "C:\Users\Argen\Products\StaffSense\docs\report\StaffSense_Отчет_Аргенбаев.docx"
$pdf = "C:\Users\Argen\Products\StaffSense\docs\report\StaffSense_Отчет_Аргенбаев.pdf"
Remove-Item $pdf -ErrorAction SilentlyContinue

$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
try {
    $doc = $word.Documents.Open($docx, $false, $false)
    # Оглавление и номера страниц должны быть актуальны до экспорта.
    $doc.Fields.Update() | Out-Null
    $doc.Repaginate()
    $pages = $doc.ComputeStatistics(2)   # wdStatisticPages
    Write-Output "PAGES=$pages"
    $doc.ExportAsFixedFormat($pdf, 17)
    $doc.Close(0)
} finally {
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
Get-Item $pdf | Select-Object FullName, Length, LastWriteTime | Format-List
