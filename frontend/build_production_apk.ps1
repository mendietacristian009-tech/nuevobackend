param(
    [Parameter(Mandatory = $true)]
    [string]$ApiBaseUrl
)

if (-not ($ApiBaseUrl.StartsWith("https://") -or $ApiBaseUrl.StartsWith("http://"))) {
    throw "ApiBaseUrl debe empezar con https:// o http://"
}

flutter clean
flutter pub get
flutter build apk --release --dart-define=API_BASE_URL=$ApiBaseUrl

Write-Host ""
Write-Host "APK generada en:"
Write-Host "build\app\outputs\flutter-apk\app-release.apk"
