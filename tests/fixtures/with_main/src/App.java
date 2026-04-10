public class App {
    public static void main(String[] args) {
        String cmd = args.length > 0 ? args[0] : "ls";
        Runtime.getRuntime().exec(cmd);
    }
}
