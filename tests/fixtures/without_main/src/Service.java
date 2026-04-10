public class Service {
    public void run(String userId) {
        String q = "SELECT * FROM users WHERE id=" + userId;
        System.out.println(q);
    }
}
