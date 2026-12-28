$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
function Invoke-AndroidTool($exePath, [string[]]$paramsList) {
    & $exePath @paramsList
    if ($LASTEXITCODE -ne 0) {throw "$exePath returned $LASTEXITCODE"}
}
New-Item -Type Directory -Force .build | Out-Null
$java = (Get-ChildItem .build -Directory -Filter 'jdk-17*' | Select-Object -First 1).FullName
if (!$java) { $java = $env:JAVA_HOME }
$tools = '.build/android-15'
$platform = '.build/android-35/android.jar'
if (!(Test-Path $platform)){
    $tools = "$env:ANDROID_HOME/build-tools/35.0.0"
    $platform = "$env:ANDROID_HOME/platforms/android-35/android.jar"
}
$stage = '.build/apk'
New-Item -Type Directory -Force "$stage/res/drawable","$stage/classes",'dist' | Out-Null
Copy-Item web/icon-192.png "$stage/res/drawable/icon.png"
Invoke-AndroidTool "$tools/aapt2.exe" @('compile','--dir',"$stage/res",'-o',"$stage/resources.zip")
Invoke-AndroidTool "$tools/aapt2.exe" @('link','-o',"$stage/raw.apk",'-I',$platform,'--manifest','android/AndroidManifest.xml',"$stage/resources.zip")
Invoke-AndroidTool "$java/bin/javac.exe" @('-encoding','UTF-8','--release','8','-classpath',$platform,'-d',"$stage/classes",'android/MainActivity.java')
Invoke-AndroidTool "$java/bin/jar.exe" @('cf',"$stage/app.jar",'-C',"$stage/classes",'.')
Invoke-AndroidTool "$java/bin/java.exe" @('-cp',"$tools/lib/d8.jar",'com.android.tools.r8.D8','--min-api','26','--lib',$platform,'--output',$stage,"$stage/app.jar")
$assets = "$stage/" + [guid]::NewGuid().ToString()
New-Item -Type Directory -Force $assets | Out-Null
Copy-Item -Recurse web "$assets/assets"
Invoke-AndroidTool "$java/bin/jar.exe" @('uf',"$stage/raw.apk",'-C',$stage,'classes.dex','-C',$assets,'assets')
Invoke-AndroidTool "$tools/zipalign.exe" @('-f','4',"$stage/raw.apk","$stage/aligned.apk")
$key = '.build/demo.jks'
if (!(Test-Path $key)){
    Invoke-AndroidTool "$java/bin/keytool.exe" @('-genkeypair','-alias','demo','-keystore',$key,'-storepass','android','-keypass','android','-keyalg','RSA','-keysize','3072','-validity','3650','-dname','CN=Sahayak Local Demo')
}
Invoke-AndroidTool "$java/bin/java.exe" @('-jar',"$tools/lib/apksigner.jar",'sign','--ks',$key,'--ks-pass','pass:android','--out','dist/Sahayak.apk',"$stage/aligned.apk")
Invoke-AndroidTool "$java/bin/java.exe" @('-jar',"$tools/lib/apksigner.jar",'verify','--verbose','dist/Sahayak.apk')
Invoke-AndroidTool "$tools/aapt.exe" @('dump','badging','dist/Sahayak.apk')
Add-Type -AssemblyName System.IO.Compression.FileSystem
$zip = [IO.Compression.ZipFile]::OpenRead("$PWD/dist/Sahayak.apk")
$root = (Resolve-Path web).Path
try {
    Get-ChildItem web -Recurse -File | ForEach-Object {
        $name = 'assets/' + $_.FullName.Substring($root.Length+1).Replace('\','/')
        $item = $zip.GetEntry($name)
        if (!$item) {throw "Missing $name"}
        $stream = $item.Open()
        try { $sha = (Get-FileHash -InputStream $stream).Hash } finally { $stream.Dispose() }
        if ($sha -ne (Get-FileHash -LiteralPath $_.FullName).Hash) {throw "Asset mismatch $name"}
    }
} finally { $zip.Dispose() }
Write-Output "All embedded web assets verified."
Get-FileHash dist/Sahayak.apk | Format-List
