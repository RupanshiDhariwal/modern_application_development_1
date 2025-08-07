from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint
from werkzeug.security import generate_password_hash, check_password_hash
from app import app
from enum import Enum

db = SQLAlchemy(app)

class StatusEnum(Enum):
    WHITELIST = "whitelist"
    BLACKLIST = "blacklist"

class User(db.Model):
    __tablename__ = 'user'
    user_id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    username = db.Column(db.String(225), unique=True, nullable=False)
    password = db.Column(db.String(512), nullable=False)
    name = db.Column(db.String(255), nullable=True)
    is_admin = db.Column(db.Boolean, nullable=False, default=False)
    role = db.Column(db.String(225), nullable=False)

    status = db.Column(db.Enum(StatusEnum), nullable=False, default=StatusEnum.WHITELIST)

    #Relationships
    playlists = db.relationship('Playlist', backref='user_playlists', lazy=True)
    songs = db.relationship('Song', backref='user_songs', lazy=True)
    lyrics = db.relationship('Lyrics', back_populates='user', overlaps='lyrics,user_lyrics')
    album = db.relationship('Album', back_populates='user',  overlaps='album,user_album')
    ratings = db.relationship('SongRating', back_populates='user', overlaps="ratings")
    lyrics_ratings = db.relationship('LyricsRating', back_populates="user",overlaps="lyrics_ratings")

    #Add a checkConstrants to ensure role is one of the specified values

    __table_args__=(
        CheckConstraint(role.in_(['user','creator','admin']), name='check_valid_role'),
    )

    @property
    def hashpassword(self):
        raise AttributeError('password is not a readable attribute')

    @hashpassword.setter
    def hashpassword(self,plaintext_password):
        self.password = generate_password_hash(plaintext_password)

    def check_password(self, password):
        return check_password_hash(self.password, password)


class Song(db.Model):
    __tablename__= 'songs'
    song_id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    thumbnail = db.Column(db.String(255), nullable=True)
    track = db.Column(db.String(512), nullable=False)
    artist = db.Column(db.String(255), nullable=False)
    album_id = db.Column(db.Integer, db.ForeignKey('album.album_id'))
    genre = db.Column(db.String(255))
    duration = db.Column(db.String(255))
    release_date = db.Column(db.DateTime)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))

    lyrics = db.relationship('Lyrics', back_populates='song')
    album = db.relationship('Album', back_populates='songs')
    ratings = db.relationship('SongRating', back_populates='song', overlaps="ratings")

class Lyrics(db.Model):
    __tablename__='lyrics'
    lyrics_id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(512), nullable=False)
    content = db.Column(db.String, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))
    song_id = db.Column(db.Integer, db.ForeignKey('songs.song_id'), nullable=True)

    song = db.relationship('Song', back_populates='lyrics')
    user = db.relationship('User', back_populates='lyrics', overlaps="lyrics,user_lyrics")

    ratings = db.relationship('LyricsRating', back_populates='lyrics', overlaps="lyrics_ratings")

class Album(db.Model):
    __tablename__='album'
    album_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    artist = db.Column(db.String(255), nullable=True)
    release_date = db.Column(db.DateTime)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'))

    songs = db.relationship('Song', back_populates='album')
    user = db.relationship('User', back_populates='album', overlaps="album,user_album")
        
class Playlist(db.Model):
    __tablename__='playlist'
    playlist_id = db.Column(db.Integer, primary_key=True)
    playlist_name = db.Column(db.String(255), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.user_id'), nullable=False)
    created_at = db.Column(db.TIMESTAMP, server_default=db.func.current_timestamp())
    
    songs = db.relationship('Song', secondary='playlist_song', backref=db.backref('playlist',lazy=True),
                             primaryjoin='Playlist.playlist_id == PlaylistSong.playlist_id',
                             secondaryjoin='PlaylistSong.song_id == Song.song_id',)

class PlaylistSong(db.Model):
    playlist_id = db.Column(db.Integer, db.ForeignKey('playlist.playlist_id'),primary_key=True)
    song_id = db.Column(db.Integer, db.ForeignKey('songs.song_id'), primary_key=True)
    position = db.Column(db.Integer)


class SongRating(db.Model):
    __tablename__='song_rating'
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey('user.user_id'))
    song_id=db.Column(db.Integer, db.ForeignKey('songs.song_id'))
    rating=db.Column(db.Integer)

    user = db.relationship('User', back_populates='ratings', overlaps="ratings")
    song = db.relationship('Song', back_populates='ratings', overlaps="ratings")

class LyricsRating(db.Model):
    __tablename__ = 'lyrics_ratings'
    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey('user.user_id'))
    lyrics_id = db.Column(db.Integer, db.ForeignKey('lyrics.lyrics_id'))
    rating=db.Column(db.Integer)

    user = db.relationship('User', back_populates='lyrics_ratings',overlaps="lyrics_ratings")
    lyrics = db.relationship('Lyrics', back_populates='ratings',overlaps="lyrics_ratings")
    

# Moved the creation of table inside the app context
with app.app_context():
    db.create_all()

    #create admin if admin does not exist
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(username='admin', hashpassword='admin', name='admin', email='admin@gmail.com', role="admin",is_admin=True)
        db.session.add(admin)
        db.session.commit()


 