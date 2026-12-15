use std::time::{Duration, SystemTime};

const MAX_ATTEMPTS: u32 = 3;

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

fn profile_from(body: Option<Profile>) -> Profile {
    match body {
        Some(profile) => Profile {
            id: profile.id,
            name: profile.name.trim_start().to_owned(),
        },
        None => Profile::default(),
    }
}

pub struct ProfileClient<T: Transport> {
    transport: T,
    sleep: fn(Duration),
    pub last_success_at: Option<SystemTime>,
}

impl<T: Transport> ProfileClient<T> {
    pub fn new(transport: T, sleep: fn(Duration)) -> Self {
        Self {
            transport,
            sleep,
            last_success_at: None,
        }
    }

    /// Returns the decoded body, or `None` when the server answers 404.
    fn get(&mut self, path: &str) -> Result<Option<Profile>, ClientError> {
        for attempt in 0..MAX_ATTEMPTS {
            if attempt > 0 {
                (self.sleep)(Duration::from_secs(1 << (attempt - 1)));
            }
            let (status, body) = self.transport.request("GET", path);
            if status == 404 {
                return Ok(None);
            }
            if status < 500 {
                self.last_success_at = Some(SystemTime::now());
                return Ok(Some(body));
            }
        }
        Err(ClientError::Transport(path.to_owned()))
    }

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
