plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }

android {
    namespace = "org.ovplanner.mobile"
    compileSdk = 35
    defaultConfig {
        applicationId = "org.ovplanner.mobile"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0"
        buildConfigField("String", "PLANNER_BASE_URL", "\"https://planner.example.invalid/\"")
    }
    buildFeatures { buildConfig = true }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

dependencies {
    testImplementation("junit:junit:4.13.2")
}
