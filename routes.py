from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory
from models import db, User, Song, Playlist, PlaylistSong, Lyrics, Album, StatusEnum, SongRating, LyricsRating
from sqlalchemy import func

from app import app

def auth_required(func):
    @wraps(func)
    def inner(*args, **kwargs):
        if 'user_id' not in session:
            flash('you need to login first.')
            return redirect(url_for('login'))
        return func(*args, **kwargs)
    return inner

def creator_required(func):
    @wraps(func)
    def inner(*args, **kwargs):
        if 'user_id' not in session:
            flash('you need to login first')
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user.role=='creator':
            flash('you are not authorized to view this page.')
            return redirect(url_for('index'))
        return func(*args, **kwargs)
    return inner

def admin_required(func):
    @wraps(func)
    def inner(*args, **kwargs):
        if 'user_id' not in session:
            flash('you need to login first')
            return redirect(url_for('login'))
        user = User.query.get(session['user_id'])
        if not user.role=='admin':
            flash('you are not authorized to view this page.')
            return redirect(url_for('index'))
        return func(*args, **kwargs)
    return inner



# Route to serve static audio files
@app.route('/static/audio/<path:filename>')
def serve_audio(filename):
    return send_from_directory('static/audio', filename)

@app.route('/static/images/<path:filename>')
def serve_image(filename):
    return send_from_directory('static/images', filename)

@app.route('/')
@auth_required
def index():
    user = User.query.get(session['user_id'])
    if user.role=='admin':
        return redirect(url_for('admin'))
    elif user.role=='creator':
        return redirect(url_for('creator'))
    elif user.role=='user':
        return redirect(url_for('user'))
    else:
        return render_template('index.html', user=user)

@app.route('/admin')
@admin_required
def admin():
    user = User.query.get(session['user_id'])
    if not user.is_admin:
        flash('you are not authorized to view this page.')
        return redirect(url_for('index'))
    total_songs=Song.query.count()
    total_albums=Album.query.count()
    total_creators=User.query.filter_by(role='creator').count()
    total_users=User.query.filter_by(role='user').count()

    songs = Song.query.all()

    # Fetch song ratings
    song_ratings = {}
    for song in songs:
        average_rating = db.session.query(func.avg(SongRating.rating)).filter_by(song_id=song.song_id).scalar()
        song.average_rating = average_rating or 0
        print('average_rating')
        print(song.average_rating)
    
    return render_template('admin.html', active_link='admin', user=user, total_albums=total_albums, total_creators=total_creators, total_songs=total_songs, total_users=total_users, songs=songs)

@app.route('/creator')
@creator_required
def creator():
    user = User.query.get(session['user_id'])
    if not user.role=='creator':
        flash('you are not authorized to view this page.')
        return redirect(url_for('index'))
    return render_template('creator.html', active_link='creator', user=user, songs=Song.query.filter_by(user_id=user.user_id).all())
    

@app.route('/user')
@auth_required
def user():
    user = User.query.get(session['user_id'])
    if not user.role=='user':
        flash('you are not authorized to view this page.')
        return redirect(url_for('index'))
    return render_template('user.html', active_link='user', user=user, songs=Song.query.all(), albums=Album.query.all(), playlists=Playlist.query.all())

#profile route
@app.route('/profile')
@auth_required
def profile():
    return render_template('profile.html', user=User.query.get(session['user_id']))

@app.route('/playlist')
@auth_required
def playlist():
    user = User.query.get(session['user_id'])
    if user.is_admin:
        flash('you are not authorized to see this page')
        return redirect('index.js')
    return render_template('playlist/playlist.html', user=user, playlists=Playlist.query.filter_by(user_id=user.user_id).all())

@app.route('/login')
def login():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def login_post():
    username = request.form.get('username')
    password = request.form.get('password')
    user = User.query.filter_by(username=username).first()
    if not user:
        flash('User does not exist')
        return redirect(url_for('login'))
    if not user.check_password(password):
        flash('invalid user/password')
        return redirect(url_for('login'))
    #login successful
    session['user_id'] = user.user_id
    return redirect(url_for('index'))


@app.route('/register')
def register():
    return render_template('register.html')


@app.route('/register', methods=['POST'])
def register_post():
    username = request.form.get('username')
    password = request.form.get('password')
    name = request.form.get('name')
    email = request.form.get('email')
    role = request.form.get('role')
    if username == '' or password == '' or email == '' or name == '' :
        flash('fill all the required fields')
        return redirect(url_for('register'))
    if User.query.filter_by(username=username).first():
        flash('User with this username already exist. Please choose some othe username')
        return redirect(url_for('register'))
    if User.query.filter_by(email=email).first():
        flash('User with this email already exist')
        return redirect(url_for('register'))
    user = User(username=username, hashpassword=password, name=name, email=email, role=role)
    db.session.add(user)
    db.session.commit()
    flash('User successfully registered.')
    return redirect(url_for('login'))

@app.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('login'))


@app.route('/song/add')
@creator_required
def add_song():
    return render_template('song/add.html', user=User.query.get(session['user_id']), albums=Album.query.all())


@app.route('/song/add', methods=['POST'])
@creator_required
def add_song_post():
    title = request.form.get('title')
    thumbnail = request.form.get('thumbnail')
    track = request.form.get('track')
    artist = request.form.get('artist')
    album = request.form.get('album')
    genre = request.form.get('genre')
    duration = request.form.get('duration')
    release_date =request.form.get('release_date')
    user_id=request.form.get('user_id')

    if title=='' or thumbnail=='' or track=='' or artist=='':
        flash('please fill the required fields title,thumbnail,track,artist')
        return redirect(url_for('add_song'))

    selected_date = datetime.strptime(release_date, '%Y-%m-%d').date()
    song = Song(title=title,thumbnail=thumbnail,track=track,artist=artist,album_id=album,genre=genre,duration=duration,release_date=selected_date, user_id=user_id)
    db.session.add(song)
    db.session.commit()
    flash('Category added successfully.')
    return redirect(url_for('creator'))

@app.route('/song/<int:id>/show')
@creator_required
def show_song(id):
    return render_template('song/show.html', user=User.query.get(session['user_id']), song=Song.query.get(id))

@app.route('/song/<int:id>/edit')
@creator_required
def edit_song(id):
    return render_template('song/edit.html', user=User.query.get(session['user_id']), song=Song.query.get(id), albums=Album.query.all())

@app.route('/song/<int:id>/edit', methods=['POST'])
@creator_required
def edit_song_post(id):
    song = Song.query.get(id)
    title = request.form.get('title')
    thumbnail = request.form.get('thumbnail')
    track = request.form.get('track')
    artist = request.form.get('artist')
    album = request.form.get('album')
    genre = request.form.get('genre')
    duration = request.form.get('duration')
    release_date = request.form.get('release_date')
    user_id = request.form.get('user_id')

    if title=='' or thumbnail=='' or track=='' or artist=='':
        flash('Please fill all the required fields')
        return redirect(url_for('edit_song', id=id))
    if release_date :
       release_date = datetime.strptime(release_date, '%Y-%m-%d').date()
       song.release_date=release_date
    song.title=title
    song.thumbnail=thumbnail
    song.track=track
    song.artist=artist
    song.album_id=album
    song.genre=genre
    song.duration=duration
    song.user_id=user_id

    db.session.commit()
    flash('Category update successfully. ')
    return redirect(url_for('creator'))

@app.route('/song/<int:id>/delete')
@auth_required
def delete_song(id):
    return render_template('song/delete.html',user=User.query.get(session['user_id']),song=Song.query.get(id))

@app.route('/song/<int:id>/delete', methods=['POST'])
@auth_required
def delete_song_post(id):
    song = Song.query.get(id)
    user = User.query.get(session['user_id'])
    if not song:
        flash('Category does not exist.')
        if user.role=='creator':
           return redirect(url_for('creator'))
        if user.role=='admin':
            return redirect(url_for('admin'))
    db.session.delete(song)
    db.session.commit()
    flash('Song deleted successfully.')
    if user.role=='creator':
      return redirect(url_for('creator'))
    if user.role=='admin':
        return redirect(url_for('admin'))

@app.route('/lyrics')
@creator_required
def lyrics():
    user = User.query.get(session['user_id'])
    if not user.role=='creator':
        flash('you are not authorized to view this page')
        return redirect(url_for('index'))
    return render_template('Lyrics/lyrics.html', active_link='lyrics', user=user , lyrics=Lyrics.query.filter_by(user_id=user.user_id).all())

@app.route('/lyrics/add')
@creator_required
def add_lyrics():
    return render_template('Lyrics/add.html', user=User.query.get(session['user_id']), songs=Song.query.all())

@app.route('/lyrics/add', methods=['POST'])
@creator_required
def add_lyrics_post():
    song_id = request.form.get('song_id')
    title = request.form.get('title')
    content = request.form.get('content') 
    user_id=request.form.get('user_id')

    if title == ''  or content == '' :
        flash('please fill required details')
        return redirect(url_for('add_lyrics'))
    lyrics = Lyrics(song_id=song_id, title=title, content=content, user_id=user_id)
    db.session.add(lyrics)
    db.session.commit()
    flash('lyrics added successfully')
    return redirect(url_for('lyrics'))

@app.route('/lyrics/<int:id>/show')
@auth_required
def show_lyrics(id):
    return render_template('Lyrics/show.html', user=User.query.get(session['user_id']), lyrics=Lyrics.query.get(id))

@app.route('/lyrics/<int:id>/edit')
@creator_required
def edit_lyrics(id):
    return render_template('Lyrics/edit.html', user=User.query.get(session['user_id']), lyrics=Lyrics.query.get(id))


@app.route('/lyrics/<int:id>/edit', methods=['POST'])
@creator_required
def edit_lyrics_post(id):
    lyrics = Lyrics.query.get(id)
    song_id=request.form.get('song_id')
    title=request.form.get('title')
    content=request.form.get('content')
    user_id=request.form.get(user_id)
    if title == '' or content == '' :
        flash('please fill all the required fields')
        return redirect(url_for('edit_lyrics', id=id))
    
    lyrics.song_id=song_id
    lyrics.title=title
    lyrics.content=content
    lyrics.user_id=user_id

    db.session.commit()
    flash('Lyrics edited successfully')
    return redirect(url_for('lyrics'))

@app.route('/lyrics/<int:id>/delete')
@auth_required
def delete_lyrics(id):
    return render_template('Lyrics/delete.html', user=User.query.get(session['user_id']), lyrics=Lyrics.query.get(id))

@app.route('/lyrics/<int:id>/delete', methods=['POST'])
@auth_required
def delete_lyrics_post(id):
    lyrics=Lyrics.query.get(id)
    user=User.query.get(session['user_id'])
    if not lyrics:
        flash('lyrics does not exist')
        if user.role=='creator':
          return redirect(url_for('lyrics'))
        if user.role=='admin':
            return redirect(url_for('adminlyrics'))
    db.session.delete(lyrics)
    db.session.commit()

    flash('lyrics deleted successfully')
    if user.role == 'creator':
      return redirect(url_for('lyrics'))
    if user.role == 'admin':
        return redirect(url_for('adminlyrics'))

@app.route('/album')
@creator_required
def album():
    user = User.query.get(session['user_id'])
    if not user.role=='creator':
        flash('you are not authorized to view this page')
        return redirect(url_for('index'))
    return render_template('album/album.html', active_link='album' , user=user, albums=Album.query.filter_by(user_id=user.user_id).all())

@app.route('/album/add')
@creator_required
def add_album():
    return render_template('/album/add.html', user=User.query.get(session['user_id']))

@app.route('/album/add', methods=['POST'])
@creator_required
def add_album_post():
    name = request.form.get('name')
    artist = request.form.get('artist')
    release_date = request.form.get('release_date')
    user_id=request.form.get('user_id')
    if name == '' :
        flash('please fill the required field')
        return redirect(url_for('add_album'))
    selected_date = datetime.strptime(release_date, '%Y-%m-%d').date()
    album = Album(name=name, artist=artist, release_date=selected_date, user_id=user_id)

    db.session.add(album)
    db.session.commit()

    flash('Album added successfully !!!')
    return redirect(url_for('album'))

@app.route('/album/<int:id>/show')
@auth_required
def show_album(id):
    return render_template('/album/show.html', user=User.query.get(session['user_id']), album=Album.query.get(id),songs=Song.query.filter_by(album_id=id).all())


@app.route('/album/<int:id>/edit')
@creator_required
def edit_album(id):
    return render_template('/album/edit.html', user=User.query.get(session['user_id']), album=Album.query.get(id))

@app.route('/album/<int:id>/edit', methods=['POST'])
@creator_required
def edit_album_post(id):
    album = Album.query.get(id)
    name = request.form.get('name')
    artist = request.form.get('artist')
    release_date = request.form.get('release_date')
    user_id=request.form.get('user_id')
    if name == '' :
        flash('please fill the required fields')
        return redirect(url_for('edit_album', id=id))
    if release_date:
        release_date = datetime.strptime(release_date, '%Y-%m-%d').date()
        album.release_date = release_date
    album.name=name
    album.artist=artist
    album.user_id=user_id
    db.session.commit()
    flash('Album edited successfully !!!')
    return redirect(url_for('album'))
    

@app.route('/album/<int:id>/delete')
@auth_required
def delete_album(id):
    return render_template('/album/delete.html', user=User.query.get(session['user_id']), album=Album.query.get(id))

@app.route('/album/<int:id>/delete', methods=['POST'])
@auth_required
def delete_album_post(id):
    album = Album.query.get(id)
    user=User.query.get(session['user_id'])
    if not album :
        flash('album does not exist')
        if user.role=='creator':
          return redirect(url_for('album'))
        if user.role=='admin':
            return redirect('adminalbum')
    db.session.delete(album)
    db.session.commit()
    flash('album deleted successfully')
    if user.role=='admin':
        return redirect(url_for('adminalbum'))
    if user.role=='creator':
       return redirect(url_for('album'))

@app.route('/playlist/newplaylist')
@auth_required
def new_playlist():
    user = User.query.get(session['user_id'])
    if user.is_admin:
        flash('you are not authorized to view this page')
        return redirect(url_for('index'))
    return render_template('playlist/new.html', user=user, playlists=Playlist.query.all())

@app.route('/playlist/newplaylist', methods=['POST'])
@auth_required
def new_playlist_post():
    playlist_name=request.form.get('playlist_name')
    user_id=request.form.get('user_id')
    if  user_id=='' or playlist_name=='':
        flash('please fill all the required fields')
        return redirect(url_for('new_playlist'))
    playlist=Playlist(playlist_name=playlist_name, user_id=user_id)

    db.session.add(playlist)
    db.session.commit()

    flash('Playlist added successfully !!!')
    return redirect(url_for('playlist'))

@app.route('/playlist/<int:id>/show')
@auth_required
def show_playlist(id):
    playlist = Playlist.query.get(id)
    songs = playlist.songs
    return render_template('/playlist/show.html',user=User.query.get(session['user_id']), playlist=playlist , songs=songs )

@app.route('/playlist/<int:id>/add_song')
@auth_required
def playlistSong(id):
    return render_template('playlist/playlistSong.html', user=User.query.get(session['user_id']), playlist=Playlist.query.get(id), songs=Song.query.all())

@app.route('/playlist/<int:id>/add_song', methods=['POST'])
@auth_required
def playlistSong_post(id):
    playlist_id=request.form.get('playlist_id')
    song_id=request.form.get('song_id')
    if playlist_id == '' or song_id == '' :
        flash('please fill all the required field')
        return redirect(url_for('playlistSong', id=id))
    
    existing_entry = PlaylistSong.query.filter_by(playlist_id=playlist_id, song_id=song_id).first()

    if existing_entry :
        flash('this song is already in the playlist.')
        return redirect(url_for('playlistSong', id=id))
    max_order = db.session.query(func.max(PlaylistSong.position)).filter_by(playlist_id=playlist_id).scalar()
    new_order = (max_order or 0) + 1
    playlistSong = PlaylistSong(playlist_id=playlist_id, song_id=song_id, position=new_order)
    db.session.add(playlistSong)
    db.session.commit()
    flash('song added successfully !!!')
    return redirect(url_for('playlist'))

@app.route('/playlist/<int:id>/edit')
@auth_required
def edit_playlist(id):
    return render_template('/playlist/edit.html', playlist=Playlist.query.get(id), user=User.query.get(session['user_id']))


@app.route('/playlist/<int:id>/edit', methods=['POST'])
@auth_required
def edit_playlist_post(id):
    playlist=Playlist.query.get(id)
    playlist_name= request.form.get('playlist_name')
    user_id=request.form.get('user_id')
    if playlist_name == '' or user_id == '' :
        flash('please fill required fields')
        return redirect(url_for('edit_playlist', id=id))
    playlist.playlist_name=playlist_name
    user_id=user_id
    db.session.commit()
    flash('playlist edited successfully !!!')
    return redirect(url_for('playlist'))

@app.route('/playlist/<int:id>/delete')
@auth_required
def delete_playlist(id):
    return render_template('/playlist/delete.html', user=User.query.get(session['user_id']), playlist=Playlist.query.get(id))

@app.route('/playlist/<int:id>/delete', methods=['POST'])
@auth_required
def delete_playlist_post(id):
    playlist=Playlist.query.get(id)
    if not playlist :
        flash('Playlist does not exist !')
        return redirect(url_for('delete_playlist', id=id))
    db.session.delete(playlist)
    db.session.commit()
    flash('playlist deleted successfully !!!')
    return redirect(url_for('playlist'))


@app.route('/allsongs')
@auth_required
def allsongs():
    user=User.query.get(session['user_id'])
    return render_template('/song/allSongs.html', user=user, active_link='allsongs' , songs=Song.query.all())

@app.route('/allplaylist')
@auth_required
def allplaylists():
    user=User.query.get(session['user_id'])
    return render_template('/playlist/allPlaylist.html', active_link='allalbums',user=user, playlists=Playlist.query.all())

@app.route('/allalbums')
@auth_required
def allalbums():
   user=User.query.get(session['user_id'])
   return render_template('/album/allAlbum.html', active_link='allalbums' , user=user, albums=Album.query.all())
   
@app.route('/alllyrics')
@auth_required
def alllyrics():
    user=User.query.get(session['user_id'])
    return render_template('/Lyrics/allLyrics.html', active_link='alllyrics',user=user, lyrics=Lyrics.query.all())
    
@app.route('/alllyrics/<int:id>/lyricpage')
@auth_required
def lyric_page(id):
    return render_template('/Lyrics/show.html',user=User.query.get(session['user_id']), lyrics=Lyrics.query.get(id))


@app.route('/register/<int:id>/confirm')
@auth_required
def registerconfirm(id):
    return render_template('/user/creatorRegister.html', user=User.query.get(id))


@app.route('/register/<int:id>/ascreator')
@auth_required
def registerascreator(id):
    user=User.query.get(id)
    if not user:
        flash('user does not exist')
        return redirect(url_for('index'))
    user.role='creator'
    db.session.commit()
    flash('You are a Creator now... explore your dashboard')
    return redirect(url_for('creator'))

@app.route('/admin/album')
@auth_required
def adminalbum():
    user = User.query.get(session['user_id'])
    if user.role=='user':
        flash('you are not authorized to view this page')
        return redirect(url_for('index'))
    return render_template('album/adminAlbum.html', active_link='adminalbum' , user=user, albums=Album.query.all())

@app.route('/admin/lyrics')
@auth_required
def adminlyrics():
    user = User.query.get(session['user_id'])
    if user.role=='user':
        flash('you are not authorized to view this page')
        return redirect(url_for('index'))
    return render_template('Lyrics/adminLyrics.html', active_link='adminlyrics', user=user , lyrics=Lyrics.query.all())

@app.route('/admin/creator')
@admin_required
def admincreator():
    user = User.query.get(session['user_id'])
    if  user.role=='user':
        flash('you are not authorized to view this page')
        return redirect(url_for('index'))
    return render_template('/adminCreator/creator.html', active_link='admincreator', user=user ,users=User.query.filter_by(role='creator').all())

@app.route('/admin/<int:id>/changestatus')
@admin_required
def changestatus(id):
     return render_template('/adminCreator/status.html', user=User.query.get(id) )



@app.route('/admin/<int:id>/changestatus', methods=['POST'])
@admin_required
def changestatus_post(id):
    status=request.form.get('status')
    user=User.query.get(id)
    if not user:
        flash('user does not exist')
        return redirect(url_for('admincreator'))
    if status=='':
        flash('please select status')
        return redirect(url_for('admincreator'))
    elif status=='WHITELIST':
        user.status=StatusEnum.WHITELIST
    else :
        user.status=StatusEnum.BLACKLIST
    db.session.commit()
    flash('Status Changed successfully')  
    return redirect(url_for('admincreator'))  
    
@app.route('/rate/<int:id>/song')
@auth_required
def ratesong(id):
    return render_template('/song/rate.html', user=User.query.get(session['user_id']), song=Song.query.get(id))
    
@app.route('/rate/<int:id>/song', methods=['POST'])
@auth_required
def songrating(id):
    user_id=request.form.get('user_id')
    song_id=id
    rating=request.form.get('rating')
    if rating=='' or song_id=='' or user_id=='' :
        flash('please fill all the required fields')
        return redirect(url_for('ratesong', id=id))
    if rating is not None:
        rating=int(rating)
    if rating > 5 or rating < 1:
        flash('please give rating between 1 to 5')
        return redirect(url_for('ratesong', id=id))
    songRating=SongRating(user_id=user_id, song_id=song_id, rating=rating)
    db.session.add(songRating)
    db.session.commit()
    return redirect(url_for('allsongs'))

@app.route('/rate/<int:id>/lyrics')
@auth_required
def ratelyrics(id):
    return render_template('/Lyrics/rate.html', user=User.query.get(session['user_id']), Lyric=Song.query.get(id))
    
@app.route('/rate/<int:id>/lyrics', methods=['POST'])
@auth_required
def lyricsrating(id):
    user_id=request.form.get('user_id')
    lyrics_id=id
    rating=request.form.get('rating')
    if rating=='' or lyrics_id=='' or user_id=='' :
        flash('please fill all the required fields')
        return redirect(url_for('ratelyrics', id=id))
    if rating is not None:
        rating=int(rating)
    if rating > 5 or rating < 1:
        flash('please give rating between 1 to 5')
        return redirect(url_for('ratelyrics', id=id))
    lyricsRating=LyricsRating(user_id=user_id, lyrics_id=lyrics_id, rating=rating)
    db.session.add(lyricsRating)
    db.session.commit()
    return redirect(url_for('alllyrics'))