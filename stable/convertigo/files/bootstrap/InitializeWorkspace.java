import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.PosixFilePermissions;
import java.security.MessageDigest;
import java.security.SecureRandom;
import java.util.*;
import com.twinsoft.convertigo.engine.util.Crypto2;
import net.bytebuddy.jar.asm.*;

/** Apply installation configuration from mounted files before the engine starts. */
class InitializeWorkspace {
    static final String BASEROW_BRIDGE_KEY = "BaserowIntegration.bridge.key.secret";
    static Path workspace, configuration, credentials, statePath;
    static Properties engine, state;
    static String env(String key, String fallback) {
        String value = System.getenv(key);
        return value == null ? fallback : value;
    }
    static Properties load(Path path) throws IOException {
        Properties p = new Properties();
        if (Files.exists(path)) try (Reader in = Files.newBufferedReader(path, StandardCharsets.UTF_8)) { p.load(in); }
        return p;
    }
    static void store(Path path, Properties p) throws IOException {
        Files.createDirectories(path.getParent());
        Path tmp = Files.createTempFile(path.getParent(), ".bootstrap-", ".tmp");
        try {
            Files.setPosixFilePermissions(tmp, PosixFilePermissions.fromString("rw-------"));
            try (OutputStream out = Files.newOutputStream(tmp)) { p.store(out, "Installation configuration"); }
            Files.move(tmp, path, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
        } finally { Files.deleteIfExists(tmp); }
    }
    static String credential(String key) throws IOException {
        String value = Files.readString(credentials.resolve(key), StandardCharsets.UTF_8);
        if (value.isEmpty()) throw new IOException("Required installation credential is empty");
        return value;
    }
    static String fingerprint(String value) throws Exception {
        byte[] digest = MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8));
        return HexFormat.of().formatHex(digest);
    }
    static boolean hasEntries(Path directory) throws IOException {
        if (!Files.isDirectory(directory)) return false;
        try (var files = Files.list(directory)) { return files.findAny().isPresent(); }
    }
    static void setCredential(String property, String file) throws IOException {
        String value = credential(file);
        String prior = engine.getProperty(property);
        if (state.getProperty("mode").equals("existing") && prior != null && !prior.equals(value))
            throw new IOException("Existing configuration and supplied credentials differ");
        engine.setProperty(property, value);
    }
    static void prepare() throws Exception {
        if (state.isEmpty()) {
            boolean existing = hasEntries(configuration) || hasEntries(workspace.resolve("projects"))
                || Files.exists(workspace.resolve(".chart-install-complete"));
            // Existing workspaces are never an invitation to rewrite identity or credentials.
            if (existing) return;
            boolean custom = env("BOOTSTRAP_CUSTOM_PASSPHRASE", "false").equals("true");
            if (custom && !env("BOOTSTRAP_CRYPTO_COMPATIBLE", "false").equals("true"))
                throw new IOException("Engine passphrase compatibility must be confirmed before new initialization");
            state.setProperty("mode", "new");
            state.setProperty("crypto.mode", custom ? "custom" : "default");
            if (custom) state.setProperty("fingerprint", fingerprint(credential("crypto-passphrase")));
            for (String key : List.of("baserow-admin-password", "billing-password", "postgres-password", "couchdb-password"))
                state.setProperty("credential." + key, fingerprint(credential(key)));
            if (env("BOOTSTRAP_REDIS_PASSWORD", "false").equals("true"))
                state.setProperty("credential.redis-password", fingerprint(credential("redis-password")));
            // Persist the identity before subsequent writes, so interrupted setup can resume safely.
            store(statePath, state);
        }
        for (String key : state.stringPropertyNames()) {
            if (key.startsWith("credential.") && !state.getProperty(key).equals(fingerprint(credential(key.substring(11)))))
                throw new IOException("Installation credential identity changed");
        }
        if (state.getProperty("mode").equals("new")) {
            boolean custom = env("BOOTSTRAP_CUSTOM_PASSPHRASE", "false").equals("true");
            String mode = state.getProperty("crypto.mode", state.containsKey("fingerprint") ? "custom" : "default");
            if (!mode.equals(custom ? "custom" : "default"))
                throw new IOException("Installation passphrase mode changed");
            if (custom) {
                String phrase = credential("crypto-passphrase");
                if (!fingerprint(phrase).equals(state.getProperty("fingerprint")))
                    throw new IOException("Installation passphrase identity changed");
                String prior = engine.getProperty("crypto.passphrase");
                if (prior != null && !prior.equals(phrase))
                    throw new IOException("Existing passphrase differs from installation identity");
                engine.setProperty("crypto.passphrase", phrase);
            } else if (engine.containsKey("crypto.passphrase")) {
                throw new IOException("Unexpected explicit passphrase during default initialization");
            }
            engine.putIfAbsent("log4j.logger.cems.Context", "WARN");
        } else if (!state.getProperty("mode").equals("existing")) {
            throw new IOException("Unknown installation identity");
        }
        // The existing mode never sets, removes or changes crypto.passphrase.
        setCredential("fullsync.couch.password", "couchdb-password");
        if (Files.exists(credentials.resolve("couchdb-username")))
            setCredential("fullsync.couch.username", "couchdb-username");
        else {
            String username = env("BOOTSTRAP_COUCH_USER", "admin");
            String prior = engine.getProperty("fullsync.couch.username");
            if (state.getProperty("mode").equals("existing") && prior != null && !prior.equals(username))
                throw new IOException("Existing CouchDB account differs from supplied configuration");
            engine.setProperty("fullsync.couch.username", username);
        }
        setCredential("billing.persistence.jdbc.password", "postgres-password");
        if (env("BOOTSTRAP_REDIS_PASSWORD", "false").equals("true"))
            setCredential("session.redis.password", "redis-password");
        store(configuration.resolve("engine.properties"), engine);
    }
    static String engineDefaultPassphrase() throws IOException {
        // Read the selected library's constant metadata without initializing Engine or its services.
        // PropertyName initializes other engine classes, so calling its enum accessor is unsuitable here.
        String resource = "com/twinsoft/convertigo/engine/EnginePropertiesManager$PropertyName.class";
        String[] result = new String[1];
        try (InputStream in = InitializeWorkspace.class.getClassLoader().getResourceAsStream(resource)) {
            if (in == null) throw new IOException("Engine property metadata is unavailable");
            new ClassReader(in).accept(new ClassVisitor(Opcodes.ASM9) {
                @Override public MethodVisitor visitMethod(int access, String name, String descriptor,
                        String signature, String[] exceptions) {
                    if (!name.equals("<clinit>")) return null;
                    return new MethodVisitor(Opcodes.ASM9) {
                        boolean next;
                        String candidate;
                        @Override public void visitLdcInsn(Object value) {
                            if (next) {
                                if (!(value instanceof String)) throw new IllegalStateException();
                                candidate = (String) value;
                                next = false;
                            } else if ("crypto.passphrase".equals(value)) next = true;
                        }
                        @Override public void visitFieldInsn(int opcode, String owner, String name, String descriptor) {
                            if (opcode == Opcodes.PUTSTATIC && owner.equals(resource.substring(0, resource.length() - 6))
                                    && name.equals("CRYPTO_PASSPHRASE")) {
                                if (candidate == null || candidate.isEmpty() || result[0] != null)
                                    throw new IllegalStateException();
                                result[0] = candidate;
                            }
                        }
                    };
                }
            }, ClassReader.SKIP_DEBUG | ClassReader.SKIP_FRAMES);
        }
        if (result[0] == null) throw new IOException("Engine default property could not be resolved");
        return result[0];
    }
    static void symbols() throws Exception {
        if (!state.getProperty("mode", "").equals("new")) return;
        String mode = state.getProperty("crypto.mode", state.containsKey("fingerprint") ? "custom" : "default");
        if (!mode.equals(env("BOOTSTRAP_CUSTOM_PASSPHRASE", "false").equals("true") ? "custom" : "default"))
            throw new IOException("Installation passphrase mode changed during initialization");
        String phrase;
        if (mode.equals("default")) {
            if (engine.containsKey("crypto.passphrase"))
                throw new IOException("Unexpected explicit passphrase during symbol initialization");
            phrase = engineDefaultPassphrase();
        } else if (mode.equals("custom")) {
            phrase = engine.getProperty("crypto.passphrase");
            if (phrase == null || !fingerprint(phrase).equals(state.getProperty("fingerprint")))
                throw new IOException("Installation passphrase identity is unavailable");
        } else throw new IOException("Unknown installation passphrase mode");
        Path path = configuration.resolve("global_symbols.properties");
        Properties symbols = load(path);
        String adminPassword = credential("baserow-admin-password");
        String billingPassword = credential("billing-password");
        if (!fingerprint(adminPassword).equals(state.getProperty("credential.baserow-admin-password"))
            || !fingerprint(billingPassword).equals(state.getProperty("credential.billing-password")))
            throw new IOException("Installation credential identity changed during initialization");
        String admin = Crypto2.encodeToHexString(phrase, adminPassword);
        String billing = Crypto2.encodeToHexString(phrase, billingPassword);
        if (admin == null || billing == null) throw new IOException("Symbol initialization failed");
        symbols.setProperty("lib_baserow.adminuser", env("BOOTSTRAP_BASEROW_EMAIL", "admin@convertigo.com"));
        symbols.setProperty("lib_baserow.password.secret", admin);
        symbols.setProperty("C8OBilling.password.secret", billing);
        store(path, symbols);
    }
    static void baserowBridge() throws Exception {
        Path path = configuration.resolve("global_symbols.properties");
        Properties symbols = load(path);
        if (symbols.containsKey(BASEROW_BRIDGE_KEY)) return;

        Properties workspaceEngine = load(configuration.resolve("engine.properties"));
        String phrase = workspaceEngine.getProperty("crypto.passphrase");
        if (phrase == null) phrase = engineDefaultPassphrase();
        byte[] random = new byte[32];
        new SecureRandom().nextBytes(random);
        String cipher = Crypto2.encodeToHexString(phrase, Base64.getEncoder().encodeToString(random));
        if (cipher == null) throw new IOException("Bridge symbol initialization failed");
        symbols.setProperty(BASEROW_BRIDGE_KEY, cipher);
        store(path, symbols);
    }
    public static void main(String[] args) {
        try {
            workspace = Path.of(env("WORKSPACE", "/workspace"));
            configuration = workspace.resolve("configuration");
            if (args.length != 1) throw new IOException("Missing initialization action");
            if (args[0].equals("baserow-bridge")) {
                baserowBridge();
                return;
            }
            credentials = Path.of(env("INSTALLATION_CREDENTIALS_DIR", "/run/convertigo-installation"));
            statePath = configuration.resolve(".chart-crypto-state");
            engine = load(configuration.resolve("engine.properties"));
            state = load(statePath);
            if (args[0].equals("prepare")) prepare();
            else if (args[0].equals("symbols")) symbols();
            else throw new IOException("Unknown initialization action");
        } catch (Throwable failure) {
            // Do not include input data or exception messages in container logs.
            System.err.println("Workspace credential initialization failed; review installation state privately");
            System.exit(1);
        }
    }
}
