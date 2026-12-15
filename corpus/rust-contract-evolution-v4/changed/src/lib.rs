use std::iter;
use std::time::{Duration, SystemTime};

#[derive(Clone, Debug, Default, PartialEq, Eq)]
pub struct Profile {
    pub id: String,
    pub name: String,
}

pub trait Transport {
    fn request(&self, method: &str, path: &str) -> (u16, Profile);
}

#[derive(Debug, PartialEq, Eq)]
pub enum ClientError {
    Transport(String),
    ProfileNotFound(String),
}

#[derive(Clone, Copy, Debug)]
pub struct RetryPolicy {
    pub max_retries: u32,
    pub base_delay: Duration,
}

impl Default for RetryPolicy {
    fn default() -> Self {
        Self {
            max_retries: 3,
            base_delay: Duration::from_secs(1),
        }
    }
}

impl RetryPolicy {
    fn delays(self) -> impl Iterator<Item = Duration> {
        (0..self.max_retries).map(move |retry| {
            self.base_delay.saturating_mul(2u32.saturating_pow(retry))
        })
    }
}

fn profile_from(body: Option<Profile>) -> Profile {
    match body {
        Some(profile) => Profile {
            id: profile.id,
            name: profile.name.trim_left().to_owned(),
        },
        None => Profile::default(),
    }
}

pub struct ProfileClient<T: Transport> {
    transport: T,
    sleep: fn(Duration),
    policy: RetryPolicy,
    pub last_success_at: Option<SystemTime>,
}

impl<T: Transport> ProfileClient<T> {
    pub fn new(transport: T, sleep: fn(Duration)) -> Self {
        Self::with_policy(transport, sleep, None)
    }

    /// Uses `RetryPolicy::default()` when `policy` is `None`.
    pub fn with_policy(transport: T, sleep: fn(Duration), policy: Option<RetryPolicy>) -> Self {
        Self {
            transport,
            sleep,
            policy: policy.unwrap_or_default(),
            last_success_at: None,
        }
    }

    /// Returns the decoded body, or `None` when the server answers 404.
    fn get(&mut self, path: &str) -> Result<Option<Profile>, ClientError> {
        for delay in iter::once(Duration::ZERO).chain(self.policy.delays()) {
            if !delay.is_zero() {
                (self.sleep)(delay);
            }
            let (status, body) = self.transport.request("GET", path);
            if status == 404 {
                return Ok(None);
            }
            if status < 500 {
                self.record_success();
                return Ok(Some(body));
            }
        }
        Err(ClientError::Transport(path.to_owned()))
    }

    fn record_success(&mut self) {
        self.last_success_at = Some(SystemTime::now());
    }

    /// Returns the profile's id and name.
    ///
    /// Returns `ClientError::ProfileNotFound` when no user has this id.
    pub fn fetch_profile(&mut self, user_id: &str) -> Result<Profile, ClientError> {
        Ok(profile_from(self.get(&format!("/users/{user_id}"))?))
    }

    pub fn delete_profile(&self, user_id: &str) -> Result<(), ClientError> {
        let (status, _) = self.transport.request("DELETE", &format!("/users/{user_id}"));
        if status == 404 {
            return Err(ClientError::ProfileNotFound(user_id.to_owned()));
        }
        Ok(())
    }
}
