package in.sahayak.demo;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.*;
import android.widget.Toast;
import java.io.*;
import java.nio.charset.StandardCharsets;

public final class MainActivity extends Activity {
    private static final String HOST = "appassets.androidplatform.net";
    private WebView web;
    private PermissionRequest pending;
    private String csv;

    private boolean local(Uri uri) {
        return "https".equals(uri.getScheme()) && HOST.equals(uri.getHost()) && uri.getPort() == -1;
    }

    private WebResourceResponse asset(Uri uri) {
        String name = uri.getPath();
        if (local(uri) && name != null && name.matches("/(vendor/)?[a-zA-Z0-9_.-]+") && !name.contains("..")) {
            String type;
            switch (name.substring(name.lastIndexOf('.')+1)) {
                case "js": case "mjs": type="text/javascript"; break;
                case "css": type="text/css"; break;
                case "html": type="text/html"; break;
                case "json": case "webmanifest": type="application/json"; break;
                case "svg": type="image/svg+xml"; break;
                case "jpg": type="image/jpeg"; break;
                case "png": type="image/png"; break;
                case "woff2": type="font/woff2"; break;
                case "wasm": type="application/wasm"; break;
                default: type="application/octet-stream";
            }
            try {
                return new WebResourceResponse(type, null, getAssets().open(name.substring(1)));
            } catch (IOException ignored) {}
        }
        return new WebResourceResponse("text/plain", "UTF-8",404,"Not Found",null,new ByteArrayInputStream(new byte[0]));
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
        web = new WebView(this);
        setContentView(web);
        if (android.os.Build.VERSION.SDK_INT >= 35) {
            web.setOnApplyWindowInsetsListener((v,insets)->{
                android.graphics.Insets safe=insets.getInsets(android.view.WindowInsets.Type.systemBars()
                        | android.view.WindowInsets.Type.displayCutout() | android.view.WindowInsets.Type.ime());
                v.setPadding(safe.left,safe.top,safe.right,safe.bottom);
                return insets;
            });
        }
        WebSettings s=web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        web.setWebViewClient(new WebViewClient(){
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                return asset(r.getUrl());
            }
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return true;}
        });
        web.setWebChromeClient(new WebChromeClient(){
            @Override public void onPermissionRequest(PermissionRequest request) {
                String[] resources=request.getResources();
                if (!local(request.getOrigin()) || resources.length!=1 || pending!=null){request.deny();return;}
                String permission;
                if(PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(resources[0])) permission=android.Manifest.permission.CAMERA;
                else if(PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(resources[0])) permission=android.Manifest.permission.RECORD_AUDIO;
                else {request.deny();return;}
                if(checkSelfPermission(permission)==PackageManager.PERMISSION_GRANTED)request.grant(resources);
                else {
                    pending=request;
                    requestPermissions(new String[]{permission}, 4);
                }
            }
            @Override public void onPermissionRequestCanceled(PermissionRequest r){if(pending==r)pending=null;}
        });
        web.addJavascriptInterface(new Export(), "RosterExport");
        web.loadUrl("https://"+HOST+"/index.html");
    }

    @Override public void onRequestPermissionsResult(int code,String[] permissions,int[] results){
        if(code==4 && pending!=null){
            PermissionRequest r=pending;pending=null;
            if(results.length==1 && results[0]==PackageManager.PERMISSION_GRANTED)r.grant(r.getResources());
            else r.deny();
        }
    }
    public final class Export {
        @JavascriptInterface public void save(String text){
            if(text==null || text.length()>4096 || !text.matches("[a-zA-Z0-9 ._,\\r\\n]+"))return;
            runOnUiThread(()->{
                csv=text;
                Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                    .setType("text/csv").putExtra(Intent.EXTRA_TITLE,text.startsWith("company,")?"sahayak-companies.csv":"sahayak-roster.csv");
                startActivityForResult(i,8);
            });
        }
    }
    @Override protected void onActivityResult(int code,int result,Intent data){
        super.onActivityResult(code,result,data);
        if(code==8 && result==RESULT_OK && data!=null && data.getData()!=null && csv!=null){
            try(OutputStream out=getContentResolver().openOutputStream(data.getData())){
                if(out==null)throw new IOException();
                out.write(csv.getBytes(StandardCharsets.UTF_8));
                Toast.makeText(this,"CSV exported",Toast.LENGTH_SHORT).show();
            }catch(IOException e){Toast.makeText(this,"Export failed",Toast.LENGTH_SHORT).show();}
        }
        csv=null;
    }
    @Override protected void onStop(){web.onPause();super.onStop();}
    @Override protected void onStart(){super.onStart();web.onResume();}
    @Override protected void onDestroy(){web.destroy();super.onDestroy();}
}
