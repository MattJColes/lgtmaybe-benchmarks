class ProfileNotFound extends RuntimeException {
    ProfileNotFound(String userId) {
        super(userId);
    }
}
